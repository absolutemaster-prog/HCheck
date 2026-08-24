from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from database import SessionLocal
from evidence_storage import EvidenceStorage
from models import ImmunityRecord, VaccinationRecord


def _records(db):
    yield from db.query(VaccinationRecord).filter(VaccinationRecord.evidence_file_url.isnot(None)).all()
    yield from db.query(ImmunityRecord).filter(ImmunityRecord.evidence_file_url.isnot(None)).all()


def referenced_storage_ids(db) -> set[str]:
    result: set[str] = set()
    prefix = "/api/v1/upload/files/"
    for record in _records(db):
        value = record.evidence_file_url or ""
        if value.startswith(prefix):
            storage_id = value[len(prefix):]
            if len(storage_id) == 32:
                result.add(storage_id)
    return result


def migrate_legacy(legacy_dir: Path, delete_source: bool) -> int:
    storage = EvidenceStorage.from_env()
    migrated: list[tuple[object, Path]] = []
    db = SessionLocal()
    try:
        for record in _records(db):
            value = record.evidence_file_url or ""
            if value.startswith("/api/v1/upload/files/"):
                continue
            basename = Path(urlparse(value).path).name
            if not basename:
                continue
            source = (legacy_dir / basename).resolve()
            if source.parent != legacy_dir.resolve() or not source.is_file():
                continue
            storage_id = storage.put(source.read_bytes())
            record.evidence_file_url = f"/api/v1/upload/files/{storage_id}"
            migrated.append((record, source))
        db.commit()
        if delete_source:
            for _, source in migrated:
                source.unlink(missing_ok=True)
        return len(migrated)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cleanup_orphans(older_than_days: int, delete: bool) -> list[str]:
    storage = EvidenceStorage.from_env()
    db = SessionLocal()
    try:
        referenced = referenced_storage_ids(db)
    finally:
        db.close()

    cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
    orphans: list[str] = []
    for storage_id in sorted(storage.list_storage_ids() - referenced):
        path = storage.root / f"{storage_id}.bin"
        modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        if modified > cutoff:
            continue
        orphans.append(storage_id)
        if delete:
            storage.delete(storage_id)
    return orphans


def main() -> None:
    parser = argparse.ArgumentParser(description="HCheck private evidence maintenance")
    sub = parser.add_subparsers(dest="command", required=True)

    migrate = sub.add_parser("migrate-legacy")
    migrate.add_argument("--legacy-dir", default="static/uploads")
    migrate.add_argument("--delete-source", action="store_true")

    cleanup = sub.add_parser("cleanup-orphans")
    cleanup.add_argument("--older-than-days", type=int, default=7)
    cleanup.add_argument("--delete", action="store_true")

    args = parser.parse_args()
    if args.command == "migrate-legacy":
        count = migrate_legacy(Path(args.legacy_dir).resolve(), args.delete_source)
        print(f"migrated={count}")
    elif args.command == "cleanup-orphans":
        ids = cleanup_orphans(max(args.older_than_days, 1), args.delete)
        print(f"orphans={len(ids)}")
        for storage_id in ids:
            print(storage_id)


if __name__ == "__main__":
    main()
