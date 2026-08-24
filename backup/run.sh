#!/bin/sh
set -eu

DATABASE_URL="$(cat "${DATABASE_URL_FILE:-/run/secrets/database_url}")"
RESTIC_PASSWORD_FILE="${RESTIC_PASSWORD_FILE:-/run/secrets/restic_password}"
RESTIC_REPOSITORY="${RESTIC_REPOSITORY:-/backup/repository}"
BACKUP_INTERVAL_SECONDS="${BACKUP_INTERVAL_SECONDS:-86400}"
export RESTIC_PASSWORD_FILE RESTIC_REPOSITORY

init_repo() {
  if ! restic snapshots >/dev/null 2>&1; then
    restic init
  fi
}

run_backup() {
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  dump="/tmp/hcheck-${stamp}.dump"
  pg_dump --format=custom --no-owner --no-acl --dbname="$DATABASE_URL" --file="$dump"
  restic backup "$dump" /evidence
  restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune
  rm -f "$dump"
}

init_repo
while true; do
  run_backup
  sleep "$BACKUP_INTERVAL_SECONDS"
done
