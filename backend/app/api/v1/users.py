
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.hospital import Hospital
from app.models.role import Role
from app.models.user_role import UserRole
from app.api.deps import require_permission, user_has_permission
from app.core.security import hash_password
from app.schemas.user import UserCreate, UserUpdate, UserWithRolesResponse
from app.services.audit_service import create_audit_log


router = APIRouter(prefix="/users", tags=["User Management"])


def serialize_user_with_roles(db: Session, user: User) -> dict:
    role_names = db.scalars(
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user.id)
        .order_by(Role.name)
    ).all()
    return {
        "id": user.id,
        "hospital_id": user.hospital_id,
        "name": user.name,
        "email": user.email,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "role_names": role_names,
    }


def platform_user_ids_query():
    return select(UserRole.user_id).join(Role, Role.id == UserRole.role_id).where(
        Role.scope == "platform"
    )


@router.post(
    "",
    response_model=UserWithRolesResponse,
    status_code=status.HTTP_201_CREATED,
)



def create_user(
    request: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("users:manage")),
):
    can_assign_roles = user_has_permission(
        db, current_user.id, "roles:assign_hospital"
    )
    is_platform_admin = user_has_permission(
        db, current_user.id, "platform:manage"
    )

    if not can_assign_roles:
        raise HTTPException(
            status_code=403,
            detail="Role assignment not allowed",
        )

    if is_platform_admin:
        target_hospital_id = request.hospital_id or current_user.hospital_id
        target_hospital = db.get(Hospital, target_hospital_id)
        if target_hospital is None or not target_hospital.is_active:
            raise HTTPException(
                status_code=400,
                detail="Target hospital does not exist or is inactive",
            )
    else:
        if request.hospital_id and request.hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=403,
                detail="Users can only be assigned to your hospital",
            )
        target_hospital_id = current_user.hospital_id

    email = str(request.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(func.lower(User.email) == email)
    )
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    role = db.scalar(
        select(Role).where(Role.name == request.role_name)
    )

    if role is None or role.scope != "hospital":
        raise HTTPException(
            status_code=400,
            detail="Invalid hospital role",
        )

    if role.name == "HOSPITAL_ADMIN" and not is_platform_admin:
        raise HTTPException(
            status_code=403,
            detail="Only platform administrators can assign HOSPITAL_ADMIN",
        )

    new_user = User(
        hospital_id=target_hospital_id,
        name=request.name.strip(),
        email=email,
        password_hash=hash_password(request.password),
        is_active=True,
    )

    try:
        db.add(new_user)
        db.flush()

        assignment = UserRole(
            user_id=new_user.id,
            role_id=role.id,
        )
        db.add(assignment)

        create_audit_log(
            db=db,
            action="USER_CREATED",
            status="SUCCESS",
            actor_user_id=current_user.id,
            hospital_id=target_hospital_id,
            resource_type="USER",
            resource_id=str(new_user.id),
            details={
                "created_user_email": new_user.email,
                "assigned_role": role.name,
            },
        )

        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Could not create user. Check for duplicate data.",
        )

    except Exception:
        db.rollback()
        raise

    return serialize_user_with_roles(db, new_user)

@router.get("", response_model=list[UserWithRolesResponse])
def list_users(
    hospital_id: UUID | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("users:manage")),
):
    is_platform_admin = user_has_permission(
        db, current_user.id, "platform:manage"
    )
    if hospital_id and not is_platform_admin and hospital_id != current_user.hospital_id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to view users for this hospital",
        )
    target_hospital_id = (
        hospital_id
        if is_platform_admin and hospital_id
        else current_user.hospital_id
    )
    statement = (
        select(User, Role.name)
        .outerjoin(UserRole, UserRole.user_id == User.id)
        .outerjoin(Role, Role.id == UserRole.role_id)
        .where(User.hospital_id == target_hospital_id)
        .order_by(User.created_at.desc(), Role.name)
    )
    if not is_platform_admin:
        statement = statement.where(User.id.not_in(platform_user_ids_query()))
    rows = db.execute(statement).all()
    users_by_id: dict[UUID, dict] = {}
    for user, role_name in rows:
        item = users_by_id.setdefault(
            user.id,
            {
                "id": user.id,
                "hospital_id": user.hospital_id,
                "name": user.name,
                "email": user.email,
                "is_active": user.is_active,
                "created_at": user.created_at,
                "role_names": [],
            },
        )
        if role_name and role_name not in item["role_names"]:
            item["role_names"].append(role_name)
    return list(users_by_id.values())


@router.get("/summary")
def get_user_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("users:manage")),
):
    is_platform_admin = user_has_permission(
        db, current_user.id, "platform:manage"
    )
    filters = [] if is_platform_admin else [User.hospital_id == current_user.hospital_id]
    total = db.scalar(
        select(func.count(User.id)).where(*filters)
    ) or 0
    active = db.scalar(
        select(func.count(User.id)).where(*filters, User.is_active.is_(True))
    ) or 0

    role_rows = db.execute(
        select(Role.name, func.count(func.distinct(User.id)))
        .select_from(User)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(*filters)
        .group_by(Role.name)
        .order_by(Role.name)
    ).all()
    assigned_users = db.scalar(
        select(func.count(func.distinct(User.id)))
        .select_from(User)
        .join(UserRole, UserRole.user_id == User.id)
        .where(*filters)
    ) or 0

    return {
        "total_users": total,
        "active_users": active,
        "inactive_users": total - active,
        "unassigned_users": total - assigned_users,
        "role_distribution": [
            {"role": role_name, "users": count}
            for role_name, count in role_rows
        ],
        "scope": "platform" if is_platform_admin else "hospital",
    }


@router.get("/{user_id}", response_model=UserWithRolesResponse)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("users:manage")),
):
    statement = select(User).where(User.id == user_id)
    if not user_has_permission(db, current_user.id, "platform:manage"):
        statement = statement.where(
            User.hospital_id == current_user.hospital_id,
            User.id.not_in(platform_user_ids_query()),
        )
    user = db.scalar(statement)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return serialize_user_with_roles(db, user)


@router.patch("/{user_id}", response_model=UserWithRolesResponse)
def update_user(
    user_id: UUID,
    request: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("users:manage")),
):
    statement = select(User).where(User.id == user_id)
    if not user_has_permission(db, current_user.id, "platform:manage"):
        statement = statement.where(
            User.hospital_id == current_user.hospital_id,
            User.id.not_in(platform_user_ids_query()),
        )
    user = db.scalar(statement)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    changes = request.model_dump(exclude_unset=True)
    changed_fields = sorted(changes)

    if "email" in changes and changes["email"] is not None:
        email = str(changes["email"]).strip().lower()

        existing_user = db.scalar(
            select(User).where(
                func.lower(User.email) == email,
                User.id != user.id,
            )
        )

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        changes["email"] = email

    for field, value in changes.items():
        setattr(user, field, value)

    if changed_fields:
        create_audit_log(
            db=db,
            action="USER_UPDATED",
            status="SUCCESS",
            actor_user_id=current_user.id,
            hospital_id=user.hospital_id,
            resource_type="USER",
            resource_id=str(user.id),
            details={"changed_fields": changed_fields},
        )

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Could not update user"
        )

    return serialize_user_with_roles(db, user)
