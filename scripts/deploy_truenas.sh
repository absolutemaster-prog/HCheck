#!/bin/sh
set -eu

ROOT="/mnt/Data/hcheck"
APP="$ROOT/app"
RELEASES="$ROOT/releases"
LOG_DIR="$ROOT/logs"
BIN_DIR="$ROOT/bin"
LOCK_DIR="$ROOT/.deploy-lock"
ENV_FILE="$APP/.env.truenas"
COMPOSE_PRODUCTION="$APP/docker-compose.production.yml"
COMPOSE_TRUENAS="$APP/docker-compose.truenas.yml"

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

cleanup() {
  if [ -n "${STAGE_DIR:-}" ] && [ -d "$STAGE_DIR" ]; then
    rm -rf -- "$STAGE_DIR"
  fi
  rmdir "$LOCK_DIR" 2>/dev/null || true
}
trap cleanup EXIT HUP INT TERM

[ "$(id -u)" -eq 0 ] || fail "Run with sudo."
[ "$ROOT" = "/mnt/Data/hcheck" ] || fail "Unsafe deployment root."
[ -d "$ROOT" ] || fail "Missing deployment root: $ROOT"
[ -d "$APP" ] || fail "Missing application directory: $APP"
[ "$(readlink -f "$APP")" = "$APP" ] || fail "Application directory must not be a symlink"
[ -f "$ENV_FILE" ] || fail "Missing $ENV_FILE"

ARCHIVE="${1:-}"
[ -n "$ARCHIVE" ] || fail "Usage: sudo deploy_truenas.sh /path/hcheck-VERSION.tar.gz"
[ -f "$ARCHIVE" ] || fail "Release archive not found: $ARCHIVE"
ARCHIVE=$(readlink -f "$ARCHIVE")
CHECKSUM="${2:-$ARCHIVE.sha256}"
[ -f "$CHECKSUM" ] || fail "Checksum file not found: $CHECKSUM"
CHECKSUM=$(readlink -f "$CHECKSUM")

case "$(basename "$ARCHIVE")" in
  hcheck-*.tar.gz) ;;
  *) fail "Unexpected release filename: $(basename "$ARCHIVE")" ;;
esac

command -v docker >/dev/null 2>&1 || fail "docker is required"
command -v rsync >/dev/null 2>&1 || fail "rsync is required"
command -v sha256sum >/dev/null 2>&1 || fail "sha256sum is required"
command -v tar >/dev/null 2>&1 || fail "tar is required"
command -v curl >/dev/null 2>&1 || fail "curl is required"
command -v install >/dev/null 2>&1 || fail "install is required"

mkdir -p "$RELEASES" "$LOG_DIR" "$BIN_DIR"
chmod 700 "$RELEASES" "$LOG_DIR" "$BIN_DIR"
mkdir "$LOCK_DIR" 2>/dev/null || fail "Another deployment is active: $LOCK_DIR"

EXPECTED_HASH=$(awk 'NR == 1 { print $1 }' "$CHECKSUM")
case "$EXPECTED_HASH" in
  *[!A-Fa-f0-9]*|'') fail "Invalid checksum file" ;;
esac
[ "${#EXPECTED_HASH}" -eq 64 ] || fail "Invalid SHA-256 length"
ACTUAL_HASH=$(sha256sum "$ARCHIVE" | awk '{ print $1 }')
[ "$EXPECTED_HASH" = "$ACTUAL_HASH" ] || fail "Release checksum verification failed"

tar -tzf "$ARCHIVE" | awk '
  BEGIN { ok=1 }
  /^\// { ok=0 }
  /(^|\/)\.\.($|\/)/ { ok=0 }
  !/^hcheck-release\// && $0 != "hcheck-release" { ok=0 }
  /(^|\/)(secrets|tls|node_modules|venv|dist|__pycache__|\.git)(\/|$)/ { ok=0 }
  /(^|\/)\.env($|\.)/ && $0 !~ /\.example$/ { ok=0 }
  /\.(pem|key|p12|pfx|dump|sqlite|db)$/ { ok=0 }
  END { exit(ok ? 0 : 1) }
' || fail "Unsafe path detected in release archive"

tar -tvzf "$ARCHIVE" | awk 'substr($1,1,1) != "-" && substr($1,1,1) != "d" { exit 1 }' \
  || fail "Release archive contains links or special files"

STAGE_DIR=$(mktemp -d "$RELEASES/.staging.XXXXXX")
case "$(readlink -f "$STAGE_DIR")" in
  "$RELEASES"/.staging.*) ;;
  *) fail "Unsafe staging directory" ;;
esac
tar -xzf "$ARCHIVE" --strip-components=1 -C "$STAGE_DIR"

for required in RELEASE-METADATA RELEASE-MANIFEST.sha256 docker-compose.production.yml docker-compose.truenas.yml backend/Dockerfile frontend/Dockerfile backup/Dockerfile scripts/deploy_truenas.sh scripts/rollback_truenas.sh; do
  [ -f "$STAGE_DIR/$required" ] || fail "Release is missing $required"
done

(cd "$STAGE_DIR" && sha256sum -c RELEASE-MANIFEST.sha256) \
  || fail "Release content manifest verification failed"

VERSION=$(sed -n 's/^version=//p' "$STAGE_DIR/RELEASE-METADATA" | head -n 1)
case "$VERSION" in
  ''|*[!A-Za-z0-9._-]*) fail "Invalid release version" ;;
esac

cp -p "$ENV_FILE" "$STAGE_DIR/.env.truenas"
chmod 600 "$STAGE_DIR/.env.truenas"

docker compose \
  --env-file "$STAGE_DIR/.env.truenas" \
  -f "$STAGE_DIR/docker-compose.production.yml" \
  -f "$STAGE_DIR/docker-compose.truenas.yml" \
  config --quiet || fail "Docker Compose validation failed"

printf 'Creating encrypted pre-deploy backup...\n'
BACKUP_SINCE=$(date -u +%Y-%m-%dT%H:%M:%SZ)
docker compose \
  --env-file "$ENV_FILE" \
  -f "$COMPOSE_PRODUCTION" \
  -f "$COMPOSE_TRUENAS" \
  restart backup >/dev/null

BACKUP_OK=0
attempt=0
while [ "$attempt" -lt 90 ]; do
  if docker compose \
    --env-file "$ENV_FILE" \
    -f "$COMPOSE_PRODUCTION" \
    -f "$COMPOSE_TRUENAS" \
    logs --since "$BACKUP_SINCE" backup 2>&1 | grep -Eq 'snapshot [[:alnum:]]+ saved'; then
    BACKUP_OK=1
    break
  fi
  attempt=$((attempt + 1))
  sleep 2
done
[ "$BACKUP_OK" -eq 1 ] || fail "Pre-deploy backup did not complete within 180 seconds"

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
SNAPSHOT="$RELEASES/code-before-$VERSION-$STAMP.tar.gz"
tar --exclude='./.env.truenas' -czf "$SNAPSHOT" -C "$APP" .
sha256sum "$SNAPSHOT" > "$SNAPSHOT.sha256"
chmod 600 "$SNAPSHOT" "$SNAPSHOT.sha256"

printf 'Installing release %s...\n' "$VERSION"
rsync -a --delete --exclude='.env.truenas' "$STAGE_DIR/" "$APP/"
printf '%s\n' "$VERSION" > "$APP/.hcheck-release"

if ! docker compose \
  --env-file "$ENV_FILE" \
  -f "$COMPOSE_PRODUCTION" \
  -f "$COMPOSE_TRUENAS" \
  up -d --build; then
  printf 'Deployment failed. Code snapshot for controlled rollback: %s\n' "$SNAPSHOT" >&2
  exit 1
fi

PUBLIC_HOST=$(sed -n 's/^PUBLIC_HOST=//p' "$ENV_FILE" | tail -n 1 | tr -d '\r"')
HTTPS_PORT=$(sed -n 's/^HTTPS_PORT=//p' "$ENV_FILE" | tail -n 1 | tr -d '\r"')
[ -n "$PUBLIC_HOST" ] || fail "PUBLIC_HOST is missing from .env.truenas"
case "$PUBLIC_HOST" in *[!A-Za-z0-9.-]*) fail "Invalid PUBLIC_HOST" ;; esac
[ -n "$HTTPS_PORT" ] || HTTPS_PORT=443
case "$HTTPS_PORT" in *[!0-9]*) fail "Invalid HTTPS_PORT" ;; esac

HEALTH_OK=0
attempt=0
while [ "$attempt" -lt 60 ]; do
  if curl -kfsS --connect-timeout 3 --max-time 5 \
    -H "Host: $PUBLIC_HOST" "https://127.0.0.1:$HTTPS_PORT/healthz" >/dev/null 2>&1; then
    HEALTH_OK=1
    break
  fi
  attempt=$((attempt + 1))
  sleep 2
done

if [ "$HEALTH_OK" -ne 1 ]; then
  docker compose --env-file "$ENV_FILE" -f "$COMPOSE_PRODUCTION" -f "$COMPOSE_TRUENAS" ps -a >&2 || true
  printf 'Health check failed. Snapshot for controlled rollback: %s\n' "$SNAPSHOT" >&2
  exit 1
fi

docker compose \
  --env-file "$ENV_FILE" \
  -f "$COMPOSE_PRODUCTION" \
  -f "$COMPOSE_TRUENAS" \
  exec -T backend python -c \
  "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=5)" \
  || fail "Backend readiness check failed"

printf '%s version=%s archive_sha256=%s snapshot=%s status=success\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$VERSION" \
  "$(sha256sum "$ARCHIVE" | awk '{print $1}')" "$SNAPSHOT" >> "$LOG_DIR/deployments.log"
chmod 600 "$LOG_DIR/deployments.log"

install -o root -g root -m 700 "$APP/scripts/deploy_truenas.sh" "$BIN_DIR/hcheck-deploy"
install -o root -g root -m 700 "$APP/scripts/rollback_truenas.sh" "$BIN_DIR/hcheck-rollback"

printf 'Deployment successful: %s\n' "$VERSION"
printf 'Rollback snapshot: %s\n' "$SNAPSHOT"
