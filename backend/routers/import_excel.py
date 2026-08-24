import pandas as pd
from io import BytesIO
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert
from audit import add_audit_event
from database import get_db
from models import Personnel, VaccinationRecord, ImmunityRecord
from security import require_admin

router = APIRouter(
    prefix="/api/v1/import",
    tags=["import"],
    dependencies=[Depends(require_admin)],
)


@router.post("/personnel")
def import_personnel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="File must be .xlsx or .xls")

    content = file.file.read()
    df = pd.read_excel(BytesIO(content))

    created = 0
    updated = 0

    for _, row in df.iterrows():
        employee_id = str(row.get("employee_id", "")).strip()
        if not employee_id:
            continue

        stmt = pg_insert(Personnel).values(
            employee_id=employee_id,
            full_name=str(row.get("full_name", "")),
            position=str(row.get("position", "")) if pd.notna(row.get("position")) else None,
            department=str(row.get("department", "")) if pd.notna(row.get("department")) else None,
            phone_number=str(row.get("phone_number", "")),
            id_card_last4=str(row.get("id_card_last4", ""))[-4:],
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["employee_id"],
            set_={
                "full_name": stmt.excluded.full_name,
                "position": stmt.excluded.position,
                "department": stmt.excluded.department,
                "phone_number": stmt.excluded.phone_number,
                "id_card_last4": stmt.excluded.id_card_last4,
            },
        )
        existed = db.query(Personnel.id).filter(Personnel.employee_id == employee_id).first() is not None
        db.execute(stmt)
        if existed:
            updated += 1
        else:
            created += 1

    add_audit_event(db, action="admin.import", outcome="success", actor=admin, object_type="personnel", metadata={"total_rows": len(df), "created": created, "updated": updated, "skipped": 0})
    db.commit()
    return {"message": f"Import complete: {created} created, {updated} updated", "total_rows": len(df), "created": created, "updated": updated, "skipped": 0}


@router.post("/vaccination-records")
def import_vaccination_records(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="File must be .xlsx or .xls")

    content = file.file.read()
    df = pd.read_excel(BytesIO(content))

    created = 0
    skipped = 0

    for _, row in df.iterrows():
        employee_id_str = str(row.get("employee_id", "")).strip()
        if not employee_id_str:
            skipped += 1
            continue

        personnel = db.query(Personnel).filter(Personnel.employee_id == employee_id_str).first()
        if not personnel:
            skipped += 1
            continue

        record = VaccinationRecord(
            employee_id=personnel.id,
            vaccine_name=str(row.get("vaccine_name", "")),
            dose_number=int(row["dose_number"]) if pd.notna(row.get("dose_number")) else None,
            date_administered=pd.to_datetime(row["date_administered"]).date(),
            location=str(row.get("location", "")) if pd.notna(row.get("location")) else None,
            evidence_file_url=str(row.get("evidence_file_url", "")) if pd.notna(row.get("evidence_file_url")) else None,
            source=str(row.get("source", "Admin Import")),
            is_verified=bool(row.get("is_verified", True)),
        )
        db.add(record)
        created += 1

    add_audit_event(db, action="admin.import", outcome="success", actor=admin, object_type="vaccination_records", metadata={"total_rows": len(df), "created": created, "updated": 0, "skipped": skipped})
    db.commit()
    return {"message": f"Import complete: {created} created, {skipped} skipped", "total_rows": len(df), "created": created, "updated": 0, "skipped": skipped}


@router.post("/immunity-records")
def import_immunity_records(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="File must be .xlsx or .xls")

    content = file.file.read()
    df = pd.read_excel(BytesIO(content))

    created = 0
    skipped = 0

    for _, row in df.iterrows():
        employee_id_str = str(row.get("employee_id", "")).strip()
        if not employee_id_str:
            skipped += 1
            continue

        personnel = db.query(Personnel).filter(Personnel.employee_id == employee_id_str).first()
        if not personnel:
            skipped += 1
            continue

        record = ImmunityRecord(
            employee_id=personnel.id,
            disease_name=str(row.get("disease_name", "")),
            test_date=pd.to_datetime(row["test_date"]).date(),
            result_status=str(row.get("result_status", "")),
            result_value=str(row.get("result_value", "")) if pd.notna(row.get("result_value")) else None,
            evidence_file_url=str(row.get("evidence_file_url", "")) if pd.notna(row.get("evidence_file_url")) else None,
            source=str(row.get("source", "Admin Import")),
            is_verified=bool(row.get("is_verified", True)),
        )
        db.add(record)
        created += 1

    add_audit_event(db, action="admin.import", outcome="success", actor=admin, object_type="immunity_records", metadata={"total_rows": len(df), "created": created, "updated": 0, "skipped": skipped})
    db.commit()
    return {"message": f"Import complete: {created} created, {skipped} skipped", "total_rows": len(df), "created": created, "updated": 0, "skipped": skipped}
