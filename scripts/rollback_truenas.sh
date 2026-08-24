#!/bin/sh
set -eu

ROOT="/mnt/Data/hcheck"
APP="$ROOT/app"
RELEASES="$ROOT/releases"
LOG_DIR="$ROOT/logs"
BIN_DIR="$ROOT/bin"
LOCK_DIR="$ROOT/.deploy-lock"
ENV_FILE="$APP/.env.truenas"

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

cleanup() {
  if [ -n "${RESTORE_DIR:-}" ] && [ -d "$RESTORE_DIR" ]; then
    rm -rf -- "$RESTORE_DIR"
  fi
  rmdir "$LOCK_DIR" 2>/dev/null || true
}
trap cleanup EXIT HUP INT TERM

[ "$(id -u)" -eq 0 ] || fail "Run with sudo."
[ "$ROOT" = "/mnt/Data/hcheck" ] || fail "Unsafe deployment root."
[ -d "$APP" ] || fail "Missing application directory"
[ "$(readlink -f "$APP")" = "$APP" ] || fail "Application directory must not be a symlink"
[ -f "$ENV_FILE" ] || fail "Missing .env.truenas"

SNAPSHOT="${1:-}"
[ -n "$SNAPSHOT" ] || fail "Usage: sudo rollback_truenas.sh /mnt/Data/hcheck/releases/code-before-*.tar.gz"
[ -f "$SNAPSHOT" ] || fail "Snapshot not found: $SNAPSHOT"
SNAPSHOT=$(readlink -f "$SNAPSHOT")
case "$SNAPSHOT" in
  "$RELEASES"/code-before-*.tar.gz) ;;
  *) fail "Snapshot must be inside $RELEASES" ;;
esac
[ -f "$SNAPSHOT.sha256" ] || fail "Snapshot checksum is missing"

command -v docker >/dev/null 2>&1 || fail "docker is required"
command -v rsync >/dev/null 2>&1 || fail "rsync is required"
command -v install >/dev/null 2>&1 || fail "install is required"

mkdir "$LOCK_DIR" 2>/dev/null || fail "Another deployment is active"
(cd "$RELEASES" && sha256sum -c "$(basename "$SNAPSHOT.sha256")") \
  || fail "Snapshot checksum verification failed"

RESTORE_DIR=$(mktemp -d "$RELEASES/.rollback.XXXXXX")
tar -xzf "$SNAPSHOT" -C "$RESTORE_DIR"
for required in docker-compose.production.yml docker-compose.truenas.yml backend/Dockerfile frontend/Dockerfile; do
  [ -f "$RESTORE_DIR/$required" ] || fail "Snapshot is missing $required"
done

PRODUCTION="$APP/docker-compose.production.yml"
TRUENAS="$APP/docker-compose.truenas.yml"
DB_REVISION=$(docker compose --env-file "$ENV_FILE" -f "$PRODUCTION" -f "$TRUENAS" \
  exec -T postgres psql -U hcheck_app -d hcheck -Atc 'SELECT version_num FROM alembic_version' | tr -d '\r')
[ -n "$DB_REVISION" ] || fail "Unable to determine current database revision"
grep -Rqs "revision = [\"']$DB_REVISION[\"']" "$RESTORE_DIR/backend/alembic/versions" \
  || fail "Snapshot does not know database revision $DB_REVISION. Restore the encrypted pre-deploy backup instead of code-only rollback."

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
CURRENT_SNAPSHOT="$RELEASES/code-before-rollback-$STAMP.tar.gz"
tar --exclude='./.env.truenas' -czf "$CURRENT_SNAPSHOT" -C "$APP" .
sha256sum "$CURRENT_SNAPSHOT" > "$CURRENT_SNAPSHOT.sha256"
chmod 600 "$CURRENT_SNAPSHOT" "$CURRENT_SNAPSHOT.sha256"

docker compose --env-file "$ENV_FILE" -f "$PRODUCTION" -f "$TRUENAS" stop web
rsync -a --delete --exclude='.env.truenas' "$RESTORE_DIR/" "$APP/"

PRODUCTION="$APP/docker-compose.production.yml"
TRUENAS="$APP/docker-compose.truenas.yml"
docker compose --env-file "$ENV_FILE" -f "$PRODUCTION" -f "$TRUENAS" up -d --build

PUBLIC_HOST=$(sed -n 's/^PUBLIC_HOST=//p' "$ENV_FILE" | tail -n 1 | tr -d '\r"')
HTTPS_PORT=$(sed -n 's/^HTTPS_PORT=//p' "$ENV_FILE" | tail -n 1 | tr -d '\r"')
[ -n "$HTTPS_PORT" ] || HTTPS_PORT=443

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
[ "$HEALTH_OK" -eq 1 ] || fail "Rollback completed but health check failed"

mkdir -p "$LOG_DIR"
printf '%s snapshot=%s db_revision=%s status=rollback-success\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$SNAPSHOT" "$DB_REVISION" >> "$LOG_DIR/deployments.log"
chmod 600 "$LOG_DIR/deployments.log"

mkdir -p "$BIN_DIR"
chmod 700 "$BIN_DIR"
install -o root -g root -m 700 "$APP/scripts/deploy_truenas.sh" "$BIN_DIR/hcheck-deploy"
install -o root -g root -m 700 "$APP/scripts/rollback_truenas.sh" "$BIN_DIR/hcheck-rollback"

printf 'Rollback successful. Pre-rollback snapshot: %s\n' "$CURRENT_SNAPSHOT"
