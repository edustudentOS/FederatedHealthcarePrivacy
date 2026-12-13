
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create_audit_log(
    db: Session,
    action: str,
    status: str = "SUCCESS",
    actor_user_id: UUID | None = None,
    hospital_id: UUID | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:

    if status not in {"SUCCESS", "FAILURE"}:
        raise ValueError("Invalid audit log status.")

    audit_log = AuditLog(
        action=action,
        status=status,
        actor_user_id=actor_user_id,
        hospital_id=hospital_id,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
    )

    db.add(audit_log)
    db.flush()

    return audit_log
