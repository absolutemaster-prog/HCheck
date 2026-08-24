import os
import re
import socket
import struct
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from audit import add_audit_event
from database import get_db
from evidence_storage import EvidenceStorage
from models import ImmunityRecord, Personnel, VaccinationRecord
from schemas import UploadResponse
from security import require_member


router = APIRouter(prefix="/api/v1/upload", tags=["upload"])

MAX_FILE_SIZE = 10 * 1024 * 1024
SAFE_STORAGE_ID = re.compile(r"^[a-f0-9]{32}$")


def _storage() -> EvidenceStorage:
    try:
        return EvidenceStorage.from_env()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Private evidence storage is unavailable") from exc


def _scan_malware(content: bytes) -> None:
    host = os.getenv("CLAMAV_HOST", "").strip()
    if not host:
        return
    port = int(os.getenv("CLAMAV_PORT", "3310"))
    try:
        with socket.create_connection((host, port), timeout=10) as sock:
            sock.sendall(b"zINSTREAM\0")
            for offset in range(0, len(content), 64 * 1024):
                chunk = content[offset:offset + 64 * 1024]
                sock.sendall(struct.pack("!I", len(chunk)))
                sock.sendall(chunk)
            sock.sendall(struct.pack("!I", 0))
            response = sock.recv(4096).decode("utf-8", errors="replace")
    except OSError as exc:
        raise HTTPException(status_code=503, detail="Evidence antivirus scanner is unavailable") from exc
    if "FOUND" in response:
        raise HTTPException(status_code=400, detail="Evidence file failed malware scan")
    if "OK" not in response:
        raise HTTPException(status_code=503, detail="Evidence antivirus scan failed")


def _detect_image(content: bytes) -> tuple[str, str] | None:
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png", "image/png"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp", "image/webp"
    return None


def _get_record(db: Session, record_type: str, record_id: UUID):
    if record_type == "vaccination":
        return db.query(VaccinationRecord).filter(VaccinationRecord.id == record_id).first()
    if record_type == "immunity":
        return db.query(ImmunityRecord).filter(ImmunityRecord.id == record_id).first()
    raise HTTPException(status_code=400, detail="Invalid record type")


@router.post("/evidence", response_model=UploadResponse)
async def upload_evidence(
    file: UploadFile = File(...),
    record_type: str = Form(...),
    record_id: UUID = Form(...),
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    record = _get_record(db, record_type, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    if record.employee_id != user.id and user.role != "admin":
        target = db.query(Personnel).filter(Personnel.id == record.employee_id).first()
        add_audit_event(
            db,
            action="evidence.modify",
            outcome="denied",
            actor=user,
            target=target,
            object_type=record_type,
            object_id=record_id,
            metadata={"reason": "not_owner"},
        )
        db.commit()
        raise HTTPException(status_code=403, detail="You cannot modify this record")

    content = await file.read(MAX_FILE_SIZE + 1)
    await file.close()
    if len(content) > MAX_FILE_SIZE:
        add_audit_event(
            db,
            action="evidence.upload",
            outcome="failure",
            actor=user,
            object_type=record_type,
            object_id=record_id,
            metadata={"reason": "file_too_large", "file_size": len(content)},
        )
        db.commit()
        raise HTTPException(status_code=413, detail="File size exceeds 10MB limit")

    try:
        _scan_malware(content)
    except HTTPException as exc:
        add_audit_event(
            db,
            action="evidence.upload",
            outcome="failure",
            actor=user,
            object_type=record_type,
            object_id=record_id,
            metadata={"reason": "malware_scan_rejected" if exc.status_code == 400 else "malware_scan_unavailable"},
        )
        db.commit()
        raise

    detected = _detect_image(content)
    if not detected:
        add_audit_event(
            db,
            action="evidence.upload",
            outcome="failure",
            actor=user,
            object_type=record_type,
            object_id=record_id,
            metadata={"reason": "unsupported_content"},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="File content is not a supported image")
    extension, detected_mime = detected
    if file.content_type and file.content_type.lower() != detected_mime:
        add_audit_event(
            db,
            action="evidence.upload",
            outcome="failure",
            actor=user,
            object_type=record_type,
            object_id=record_id,
            metadata={"reason": "mime_mismatch", "file_type": detected_mime},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="File type does not match its content")

    storage_id = _storage().put(content)
    file_url = f"/api/v1/upload/files/{storage_id}"
    record.evidence_file_url = file_url
    record.is_verified = False
    target = db.query(Personnel).filter(Personnel.id == record.employee_id).first()
    add_audit_event(
        db,
        action="evidence.upload",
        outcome="success",
        actor=user,
        target=target,
        object_type=record_type,
        object_id=record_id,
        metadata={"file_size": len(content), "file_type": detected_mime},
    )
    db.commit()

    return UploadResponse(
        file_url=file_url,
        filename=storage_id,
        record_type=record_type,
        record_id=str(record_id),
    )


@router.get("/files/{storage_id}")
def download_evidence(
    storage_id: str,
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    if not SAFE_STORAGE_ID.fullmatch(storage_id):
        raise HTTPException(status_code=404, detail="File not found")

    file_url = f"/api/v1/upload/files/{storage_id}"
    record = (
        db.query(VaccinationRecord)
        .filter(VaccinationRecord.evidence_file_url == file_url)
        .first()
    )
    if not record:
        record = (
            db.query(ImmunityRecord)
            .filter(ImmunityRecord.evidence_file_url == file_url)
            .first()
        )
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    target = db.query(Personnel).filter(Personnel.id == record.employee_id).first()
    if record.employee_id != user.id and user.role != "admin":
        add_audit_event(
            db,
            action="evidence.view",
            outcome="denied",
            actor=user,
            target=target,
            object_type="evidence_file",
            object_id=record.id,
            metadata={"reason": "not_owner"},
        )
        db.commit()
        raise HTTPException(status_code=403, detail="You cannot access this file")

    try:
        content = _storage().get(storage_id)
    except (FileNotFoundError, ValueError):
        raise HTTPException(status_code=404, detail="File not found")
    detected = _detect_image(content)
    if not detected:
        raise HTTPException(status_code=500, detail="Stored evidence is invalid")
    extension, media_type = detected
    add_audit_event(
        db,
        action="evidence.view",
        outcome="success",
        actor=user,
        target=target,
        object_type="evidence_file",
        object_id=record.id,
    )
    db.commit()
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'inline; filename="evidence{extension}"',
        },
    )

