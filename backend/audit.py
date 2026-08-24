from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy.orm import Session

from models import AuditEvent, Personnel


_ALLOWED_METADATA_KEYS = {
    "reason",
    "method",
    "attempt",
    "revoked_count",
    "record_type",
    "approved",
    "fields",
    "total_rows",
    "created",
    "updated",
    "skipped",
    "old_role",
    "new_role",
    "page_size",
    "file_size",
    "file_type",
}


def _safe_metadata(metadata: Mapping[str, Any] | None) -> dict[str, Any]:
    if not metadata:
        return {}
    safe: dict[str, Any] = {}
    for key, value in metadata.items():
        if key not in _ALLOWED_METADATA_KEYS:
            continue
        if isinstance(value, (str, int, float, bool)) or value is None:
            safe[key] = value
        elif isinstance(value, (list, tuple)):
            safe[key] = [
                item for item in value
                if isinstance(item, (str, int, float, bool)) or item is None
            ][:50]
    return safe


def add_audit_event(
    db: Session,
    *,
    action: str,
    outcome: str,
    actor: Personnel | None = None,
    target: Personnel | None = None,
    target_employee_id: str | None = None,
    object_type: str | None = None,
    object_id: str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_personnel_id=actor.id if actor else None,
        actor_employee_id=actor.employee_id if actor else None,
        actor_role=actor.role if actor else "anonymous",
        target_personnel_id=target.id if target else None,
        target_employee_id=target.employee_id if target else target_employee_id,
        action=action[:64],
        outcome=outcome,
        object_type=object_type[:64] if object_type else None,
        object_id=str(object_id)[:64] if object_id is not None else None,
        metadata_json=_safe_metadata(metadata),
    )
    db.add(event)
    return event


def add_view_events(
    db: Session,
    *,
    action: str,
    actor: Personnel,
    targets: Iterable[Personnel],
    object_type: str,
) -> int:
    seen: set[str] = set()
    count = 0
    for target in targets:
        key = str(target.id)
        if key in seen:
            continue
        seen.add(key)
        add_audit_event(
            db,
            action=action,
            outcome="success",
            actor=actor,
            target=target,
            object_type=object_type,
        )
        count += 1
    return count
