from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.services.audit_service import create_audit_log
from app.models.refresh_token import RefreshToken
from app.core.token_service import hash_refresh_token

from app.database import get_db
from app.models.user import User
from app.models.user_role import UserRole
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.permission import Permission
from app.models.hospital import Hospital
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
    UserResponse,
    UserProfileResponse,
)
from app.core.security import verify_password
from app.core.jwt import create_access_token
from app.core.token_service import (
    create_refresh_token,
    rotate_refresh_token,
    revoke_refresh_token,
)
from app.api.deps import get_current_user


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    email = str(request.email).strip().lower()

    user = db.scalar(
        select(User).where(func.lower(User.email) == email)
    )

    if user is None or not verify_password(
        request.password,
        user.password_hash,
    ):
        try:
            create_audit_log(
                db=db,
                action="LOGIN_FAILURE",
                status="FAILURE",
                details={"email": email},
            )
            db.commit()
        except Exception:
            db.rollback()
            raise

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    hospital = db.get(Hospital, user.hospital_id)

    if hospital is None or not hospital.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hospital account is inactive",
        )

    try:
        access_token = create_access_token(
            user_id=str(user.id),
            hospital_id=str(user.hospital_id),
        )

        refresh_token = create_refresh_token(db, user.id)

        create_audit_log(
            db=db,
            action="LOGIN_SUCCESS",
            status="SUCCESS",
            actor_user_id=user.id,
            hospital_id=user.hospital_id,
            resource_type="USER",
            resource_id=str(user.id),
            details={"email": user.email},
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )

@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: RefreshRequest,
    db: Session = Depends(get_db),
):
    try:
        result = rotate_refresh_token(
            db=db,
            raw_token=request.refresh_token,
        )

        if result is None:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, expired, or revoked refresh token",
            )

        user_id, new_refresh_token = result
        user = db.get(User, user_id)

        if user is None or not user.is_active:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is unavailable",
            )

        hospital = db.get(Hospital, user.hospital_id)

        if hospital is None or not hospital.is_active:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital account is inactive",
            )

        new_access_token = create_access_token(
            user_id=str(user.id),
            hospital_id=str(user.hospital_id),
        )

        db.commit()

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
        )

    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise

@router.post("/logout")
def logout(
    request: LogoutRequest,
    db: Session = Depends(get_db),
):
    try:
        revoked = revoke_refresh_token(
            db=db,
            raw_token=request.refresh_token,
        )

        if not revoked:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or already revoked refresh token",
            )

        token_record = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash
                == hash_refresh_token(request.refresh_token)
            )
        )

        user = db.get(User, token_record.user_id)

        create_audit_log(
            db=db,
            action="LOGOUT",
            status="SUCCESS",
            actor_user_id=user.id if user else None,
            hospital_id=user.hospital_id if user else None,
            resource_type="USER",
            resource_id=str(user.id) if user else None,
            details={"event": "Refresh token revoked"},
        )

        db.commit()

    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise

    return {"message": "Logout completed"}

@router.get("/me", response_model=UserProfileResponse)
def get_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_rows = db.execute(
        select(Role.name, Permission.permission_key)
        .join(UserRole, UserRole.role_id == Role.id)
        .outerjoin(RolePermission, RolePermission.role_id == Role.id)
        .outerjoin(Permission, Permission.id == RolePermission.permission_id)
        .where(UserRole.user_id == current_user.id)
    ).all()
    return UserProfileResponse(
        id=str(current_user.id),
        name=current_user.name,
        email=current_user.email,
        hospital_id=str(current_user.hospital_id),
        is_active=current_user.is_active,
        roles=sorted({role for role, _ in role_rows}),
        permissions=sorted({permission for _, permission in role_rows if permission}),
    )
