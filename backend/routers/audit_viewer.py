from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from audit import add_audit_event
from database import get_db
from models import AuditEvent, Personnel
from schemas import AuditEventPage, AuditEventResponse
from security import require_auditor


router = APIRouter(
    prefix="/api/v1/audit",
    tags=["audit"],
    dependencies=[Depends(require_auditor)],
)


@router.get("/events", response_model=AuditEventPage)
def list_audit_events(
    q: Optional[str] = Query(None, max_length=100),
    action: Optional[str] = Query(None, max_length=64),
    outcome: Optional[str] = Query(None, pattern=r"^(success|failure|denied|pending)$"),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    auditor: Personnel = Depends(require_auditor),
):
    query = db.query(AuditEvent)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                AuditEvent.actor_employee_id.ilike(pattern),
                AuditEvent.target_employee_id.ilike(pattern),
                AuditEvent.action.ilike(pattern),
                AuditEvent.object_type.ilike(pattern),
                AuditEvent.object_id.ilike(pattern),
            )
        )
    if action:
        query = query.filter(AuditEvent.action == action.strip())
    if outcome:
        query = query.filter(AuditEvent.outcome == outcome)
    if date_from:
        query = query.filter(AuditEvent.occurred_at >= date_from)
    if date_to:
        query = query.filter(AuditEvent.occurred_at <= date_to)

    total = query.count()
    rows = (
        query.order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    add_audit_event(
        db,
        action="audit.viewer.read",
        outcome="success",
        actor=auditor,
        object_type="audit_event",
        metadata={"page_size": len(rows)},
    )
    db.commit()

    items = [
        AuditEventResponse(
            id=row.id,
            occurred_at=row.occurred_at,
            actor_employee_id=row.actor_employee_id,
            actor_role=row.actor_role,
            target_employee_id=row.target_employee_id,
            action=row.action,
            outcome=row.outcome,
            object_type=row.object_type,
            object_id=row.object_id,
            metadata=row.metadata_json or {},
        )
        for row in rows
    ]
    return {"items": items, "total": total, "skip": skip, "limit": limit}
