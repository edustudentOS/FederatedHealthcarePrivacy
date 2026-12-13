from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.user import User
from app.api.deps import require_permission, user_has_permission
from app.schemas.audit_log import (
    AuditLogResponse,
    AuditLogListResponse,
)

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"],
)


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str | None = Query(None, min_length=1, max_length=100),
    resource_type: str | None = Query(None, min_length=1, max_length=100),
    resource_id: str | None = Query(None, min_length=1, max_length=100),
    log_status: str | None = Query(None, alias="status"),
    actor_user_id: UUID | None = Query(None),
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    hospital_id: UUID | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("audit:read")),
):
    filters = []

    is_platform_admin = user_has_permission(
        db,
        current_user.id,
        "platform:manage",
    )

    # Hospital-level tenant isolation
    if not is_platform_admin:
        filters.append(
            AuditLog.hospital_id == current_user.hospital_id
        )
    elif hospital_id is not None:
        filters.append(AuditLog.hospital_id == hospital_id)

    if action:
        filters.append(AuditLog.action == action.strip().upper())

    if resource_type:
        filters.append(AuditLog.resource_type == resource_type.strip().upper())

    if resource_id:
        filters.append(AuditLog.resource_id == resource_id.strip())

    if log_status:
        normalized_status = log_status.strip().upper()

        if normalized_status not in {"SUCCESS", "FAILURE"}:
            raise HTTPException(
                status_code=400,
                detail="Status must be SUCCESS or FAILURE",
            )

        filters.append(AuditLog.status == normalized_status)

    if actor_user_id:
        filters.append(AuditLog.actor_user_id == actor_user_id)

    if start_date:
        filters.append(AuditLog.created_at >= start_date)

    if end_date:
        filters.append(AuditLog.created_at <= end_date)

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date",
        )

    count_statement = (
        select(func.count())
        .select_from(AuditLog)
        .where(*filters)
    )

    total = db.scalar(count_statement) or 0

    statement = (
        select(AuditLog)
        .where(*filters)
        .order_by(AuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    records = db.scalars(statement).all()

    return AuditLogListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=records,
    )
