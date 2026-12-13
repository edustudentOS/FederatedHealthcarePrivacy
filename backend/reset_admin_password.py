"""Interactively reset the configured platform admin password.

Run from the backend directory so Settings loads backend/.env:
    python reset_admin_password.py
"""

from datetime import datetime, timezone
from getpass import getpass

from sqlalchemy import func, select, update

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.services.audit_service import create_audit_log
from bootstrap_admin import ADMIN_EMAIL


def main() -> int:
    password = getpass("New admin password (minimum 12 characters): ")
    confirmation = getpass("Confirm new admin password: ")
    if password != confirmation:
        print("Error: passwords did not match.")
        return 1
    if len(password) < 12:
        print("Error: password must contain at least 12 characters.")
        return 1

    db = SessionLocal()
    try:
        user = db.scalar(
            select(User).where(func.lower(User.email) == ADMIN_EMAIL.lower())
        )
        if user is None:
            print("Admin account not found in this database.")
            print("For a fresh database, run migrations, seed RBAC, then bootstrap_admin.py.")
            return 1

        user.password_hash = hash_password(password)
        now = datetime.now(timezone.utc)
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        create_audit_log(
            db=db,
            action="LOCAL_ADMIN_PASSWORD_RESET",
            hospital_id=user.hospital_id,
            resource_type="USER",
            resource_id=str(user.id),
            details={"method": "local recovery utility"},
        )
        db.commit()
        print("Admin password reset successfully. Existing refresh sessions were revoked.")
        if not user.is_active:
            print("Note: the account is inactive; a platform administrator must reactivate it.")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
