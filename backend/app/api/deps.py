from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.jwt import decode_access_token
from app.models.user import User
from app.models.hospital import Hospital
from app.models.user_role import UserRole
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.permission import Permission



bearer_scheme = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:

    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(payload["sub"])
        hospital_id = UUID(payload["hospital_id"])

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise credentials_error

    user = db.get(User, user_id)

    if (
        user is None
        or not user.is_active
        or user.hospital_id != hospital_id
    ):
        raise credentials_error

    hospital = db.get(Hospital, user.hospital_id)

    if hospital is None or not hospital.is_active:
        raise HTTPException(
            status_code=403,
            detail="Hospital account is inactive",
        )

    return user

def user_has_permission(
    db: Session,
    user_id: UUID,
    permission_key: str,
) -> bool:
    statement = (
        select(Permission.id)
        .join(
            RolePermission,
            RolePermission.permission_id == Permission.id,
        )
        .join(
            Role,
            Role.id == RolePermission.role_id,
        )
        .join(
            UserRole,
            UserRole.role_id == Role.id,
        )
        .where(
            UserRole.user_id == user_id,
            Permission.permission_key == permission_key,
        )
        .limit(1)
    )

    return db.scalar(statement) is not None


def require_permission(permission_key: str):
    def permission_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:

        if not user_has_permission(
            db,
            current_user.id,
            permission_key,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission required: {permission_key}",
            )

        return current_user

    return permission_checker


def require_hospital_access(
    hospital_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """
    Allows access to the user's own hospital.
    Cross-hospital access requires platform:manage.
    """

    if current_user.hospital_id == hospital_id:
        return current_user

    if user_has_permission(
        db,
        current_user.id,
        "platform:manage",
    ):
        return current_user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not authorized to access this hospital",
    )
