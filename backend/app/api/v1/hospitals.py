
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.hospital import Hospital
from app.services.audit_service import create_audit_log
from app.models.user import User
from app.schemas.hospital import (
    HospitalCreate,
    HospitalResponse,
    HospitalStatusUpdate,
    HospitalUpdate,
)
from app.api.deps import (
    require_permission,
    require_hospital_access,
)


router = APIRouter(
    prefix="/hospitals",
    tags=["Hospital Management"],
)


# 1. Register a hospital: platform administrators only
@router.post(
    "",
    response_model=HospitalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_hospital(
    request: HospitalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("platform:manage")
    ),
):
    existing_hospital = db.scalar(
        select(Hospital).where(
            Hospital.code == request.code
        )
    )

    if existing_hospital:
        raise HTTPException(
            status_code=409,
            detail="Hospital code already exists",
        )

    hospital = Hospital(
        name=request.name,
        code=request.code,
        is_active=True,
    )

    try:
        db.add(hospital)
        db.flush()

        create_audit_log(
            db=db,
            action="HOSPITAL_CREATED",
            status="SUCCESS",
            actor_user_id=current_user.id,
            hospital_id=hospital.id,
            resource_type="HOSPITAL",
            resource_id=str(hospital.id),
            details={
                "hospital_name": hospital.name,
                "hospital_code": hospital.code,
            },
        )

        db.commit()
        db.refresh(hospital)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Hospital code already exists",
        )

    except Exception:
        db.rollback()
        raise

    return hospital

# 2. Retrieve one hospital: own hospital or platform administrator
@router.get(
    "/{hospital_id}",
    response_model=HospitalResponse,
)
def get_hospital(
    hospital_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_hospital_access
    ),
):
    hospital = db.get(Hospital, hospital_id)

    if hospital is None:
        raise HTTPException(
            status_code=404,
            detail="Hospital not found",
        )

    return hospital


# 3. List hospitals: platform administrators only
@router.get(
    "",
    response_model=list[HospitalResponse],
)
def list_hospitals(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("platform:manage")
    ),
):
    statement = select(Hospital).order_by(Hospital.name)

    return db.scalars(statement).all()


@router.patch(
    "/{hospital_id}",
    response_model=HospitalResponse,
)
def update_hospital(
    hospital_id: UUID,
    request: HospitalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("platform:manage")),
):
    changes = request.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide a hospital name or code to update")
    if any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Hospital name and code cannot be null")

    hospital = db.get(Hospital, hospital_id)
    if hospital is None:
        raise HTTPException(status_code=404, detail="Hospital not found")

    old_values = {key: getattr(hospital, key) for key in changes}
    if "name" in changes:
        changes["name"] = changes["name"].strip()
        if len(changes["name"]) < 2:
            raise HTTPException(status_code=422, detail="Hospital name must contain at least 2 characters")
    if "code" in changes:
        changes["code"] = changes["code"].strip()
        if len(changes["code"]) < 2:
            raise HTTPException(status_code=422, detail="Hospital code must contain at least 2 characters")
        duplicate = db.scalar(
            select(Hospital.id).where(
                Hospital.code == changes["code"],
                Hospital.id != hospital_id,
            )
        )
        if duplicate:
            raise HTTPException(status_code=409, detail="Hospital code already exists")

    for key, value in changes.items():
        setattr(hospital, key, value)

    try:
        create_audit_log(
            db=db,
            action="HOSPITAL_UPDATED",
            status="SUCCESS",
            actor_user_id=current_user.id,
            hospital_id=hospital.id,
            resource_type="HOSPITAL",
            resource_id=str(hospital.id),
            details={
                "changed_fields": sorted(changes),
                "previous_values": old_values,
            },
        )
        db.commit()
        db.refresh(hospital)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Hospital code already exists") from exc
    except Exception:
        db.rollback()
        raise

    return hospital


# 4. Update hospital active status: platform administrators only
@router.patch(
    "/{hospital_id}/status",
    response_model=HospitalResponse,
)
def update_hospital_status(
    hospital_id: UUID,
    request: HospitalStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("platform:manage")
    ),
):
    hospital = db.get(Hospital, hospital_id)

    if hospital is None:
        raise HTTPException(
            status_code=404,
            detail="Hospital not found",
        )

    old_status = hospital.is_active
    new_status = request.is_active

    hospital.is_active = new_status

    try:
        create_audit_log(
            db=db,
            action="HOSPITAL_STATUS_UPDATED",
            status="SUCCESS",
            actor_user_id=current_user.id,
            hospital_id=hospital.id,
            resource_type="HOSPITAL",
            resource_id=str(hospital.id),
            details={
                "old_is_active": old_status,
                "new_is_active": new_status,
            },
        )

        db.commit()
        db.refresh(hospital)

    except Exception:
        db.rollback()
        raise

    return hospital
