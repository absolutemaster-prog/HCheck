# HCheck Production Deployment

## Required secrets

Create `secrets/` locally (git-ignored) with:

- `postgres_password.txt`
- `database_url.txt` — e.g. PostgreSQL URL using host `postgres`
- `line_channel_id.txt`
- `line_channel_secret.txt`
- `evidence_key.txt` — URL-safe base64 encoding of exactly 32 random bytes
- `restic_password.txt` — long random password for encrypted backups

TLS files must be mounted as `tls/fullchain.pem` and `tls/privkey.pem`. Do not bake secrets or certificates into images.

## Private evidence storage

Evidence is authorized on every request and stored as AES-256-GCM ciphertext on the `evidence_data` volume. The database stores only a random storage ID URL such as `/api/v1/upload/files/<random-id>`; original user filenames are never used for storage.

Before migrating legacy files, take a database and evidence backup. Preview legacy migration first:

```bash
cd backend
python manage_evidence.py migrate-legacy --legacy-dir static/uploads
```

After verifying the new encrypted copies and database references, repeat with `--delete-source` to remove migrated legacy files.

Orphan cleanup is dry-run by default and uses a 7-day grace period:

```bash
python manage_evidence.py cleanup-orphans --older-than-days 7
python manage_evidence.py cleanup-orphans --older-than-days 7 --delete
```

Referenced evidence is retained according to the health-record lifecycle. Orphans are never automatically deleted immediately. Production backups retain 7 daily, 4 weekly and 6 monthly snapshots.

Optional ClamAV scanning is supported. Start the `antivirus` Compose profile and set `CLAMAV_HOST=clamav`. If configured, uploads fail closed when ClamAV is unavailable or reports malware.

## Deployment

Set `PUBLIC_HOST`, `PUBLIC_ORIGIN`, `HTTP_PORT` and `HTTPS_PORT` in a local `.env.production` based on `.env.production.example`, install TLS files and secrets, then validate and deploy directly with Docker:

```bash
docker compose --env-file .env.production -f docker-compose.production.yml config
docker compose --env-file .env.production -f docker-compose.production.yml build
docker compose --env-file .env.production -f docker-compose.production.yml up -d
```

For ClamAV:

```bash
docker compose --profile antivirus --env-file .env.production -f docker-compose.production.yml up -d
```

The migration one-shot service must complete successfully before the backend starts. PostgreSQL and FastAPI have no host-published ports; only the HTTPS reverse proxy is internet-facing.

### Versioned TrueNAS releases (direct Docker, no Git CI)

The release workflow updates only `/mnt/Data/hcheck/app`. It preserves `.env.truenas` and never writes to the PostgreSQL, evidence, backup, secrets, or TLS directories. Every deployment verifies two SHA-256 layers, rejects unsafe archive paths and sensitive file types, completes an encrypted backup, and captures a code snapshot before installing the new release.

One-time installer setup from Windows:

```powershell
scp D:\HCheck\scripts\deploy_truenas.sh D:\HCheck\scripts\rollback_truenas.sh truenas_admin@192.168.1.184:/tmp/
```

Then on TrueNAS:

```bash
sudo install -d -o root -g root -m 700 /mnt/Data/hcheck/bin /mnt/Data/hcheck/releases /mnt/Data/hcheck/logs
sudo install -d -o "$USER" -g "$(id -gn)" -m 750 /mnt/Data/hcheck/incoming
sudo install -o root -g root -m 700 /tmp/deploy_truenas.sh /mnt/Data/hcheck/bin/hcheck-deploy
sudo install -o root -g root -m 700 /tmp/rollback_truenas.sh /mnt/Data/hcheck/bin/hcheck-rollback
```

Build a release package on Windows. Use a unique, sortable version for every release:

```powershell
cd D:\HCheck
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build_truenas_release.ps1 -Version 2026.08.24-01
```

The builder uses an explicit allowlist and scans the staged files for values found in the local ignored `secrets/` directory. It produces the archive and its checksum under `release/`.

After the first setup, the complete Windows workflow can be run from one batch file. It builds the release, asks for an explicit confirmation, uploads all files through SCP, installs the trusted scripts through SSH, runs the backup/deployment/health checks, and removes only its exact temporary upload files after success:

```bat
D:\HCheck\scripts\deploy_truenas.bat 2026.08.24-02
```

Omit the version to generate one from the current local date and time:

```bat
D:\HCheck\scripts\deploy_truenas.bat
```

The batch file contains only the SSH username, host, and fixed TrueNAS root. It never stores an SSH password, LINE secret, database password, or sudo password. Use SSH key authentication when practical; otherwise Windows OpenSSH and `sudo` prompt interactively.

When started by double-clicking, the batch window remains open after success, cancellation, or failure until a key is pressed. It also writes the latest local state to `D:\HCheck\release\last-deploy-status.txt`. The authoritative completed deployment record remains `/mnt/Data/hcheck/logs/deployments.log` on TrueNAS.

Transfer both files:

```powershell
scp D:\HCheck\release\hcheck-2026.08.24-01.tar.gz D:\HCheck\release\hcheck-2026.08.24-01.tar.gz.sha256 truenas_admin@192.168.1.184:/mnt/Data/hcheck/incoming/
```

Deploy on TrueNAS:

```bash
sudo /mnt/Data/hcheck/bin/hcheck-deploy /mnt/Data/hcheck/incoming/hcheck-2026.08.24-01.tar.gz
```

On success the deployer prints the exact pre-deploy code snapshot and updates the trusted deploy/rollback scripts in `/mnt/Data/hcheck/bin`. Review the status and deployment log:

```bash
cd /mnt/Data/hcheck/app
sudo docker compose --env-file .env.truenas -f docker-compose.production.yml -f docker-compose.truenas.yml ps -a
sudo tail -n 20 /mnt/Data/hcheck/logs/deployments.log
```

For a code rollback, select the exact snapshot printed by the failed deployment:

```bash
sudo /mnt/Data/hcheck/bin/hcheck-rollback /mnt/Data/hcheck/releases/code-before-VERSION-TIMESTAMP.tar.gz
```

The rollback script refuses a code-only rollback when the snapshot does not contain the database's current Alembic revision. In that case, restore the encrypted pre-deploy database and evidence backup into an isolated new volume; do not force a code rollback or run `alembic downgrade` blindly.

### Local staging on Windows

The helper below creates ignored local-only secrets and a 30-day self-signed certificate. It reuses the LINE staging credentials already present in `backend/.env` without displaying them. Never reuse the generated certificate or database/restic passwords for a real production host.

```powershell
.\backend\venv\Scripts\python.exe scripts\prepare_local_staging.py
docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
docker compose --env-file .env.production -f docker-compose.production.yml ps -a
```

The default local staging ports are `8080` and `8443`, leaving normal host ports `80/443` untouched. A real production host should use ports `80/443`, a trusted certificate and its real public origin.

Run the direct container security gate without Git CI:

```powershell
.\scripts\scan_images.ps1
```

## Health and readiness

- Proxy: `/healthz`
- Backend liveness: `/health/live`
- Backend readiness: `/health/ready` (checks PostgreSQL and required Alembic revision)

Monitor container health, HTTP 5xx/429 rates, backup failures, PostgreSQL disk usage and restic snapshot age.

## Backups and restore test

The `backup` service runs `pg_dump` and backs up both the dump and encrypted evidence volume with Restic. The Restic repository is itself encrypted.

At least monthly, restore the latest snapshot into an isolated environment, restore the PostgreSQL custom-format dump into a new database, mount the restored evidence directory with the same evidence encryption key, then verify `/health/ready` and a sample authorized evidence download. Never test restore against production in place.

Run the automated isolated restore drill directly with Docker:

```powershell
.\scripts\verify_backup_restore.ps1
```

The script only accepts the disposable project name `hcheck-restore-drill`, verifies revision `0004_auditor_role`, checks all expected tables, decrypts a restored synthetic evidence file, and removes its test containers and volumes in a `finally` block.

## Rollback procedure

1. Stop incoming writes (maintenance page or stop `web`).
2. Capture a fresh database/evidence backup if the failure still permits it.
3. Roll application images back to the previously known-good image tags.
4. If the failed release included a forward-only database migration, restore the pre-deploy encrypted backup into a new PostgreSQL volume rather than manually editing production data.
5. Restore the matching evidence snapshot and matching encryption key.
6. Start `postgres`, run the matching migration state, then `backend`, then `web`.
7. Verify `/health/ready`, login, authorization matrix and evidence access before reopening traffic.
8. Preserve failed-release logs and audit records for investigation.

Do not run `alembic downgrade` blindly on health data; prefer a tested restore when a migration is not explicitly reversible.
