
from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.hospital import Hospital
from app.core.security import hash_password


HOSPITAL_ID = "783a97ac-0f9c-43b1-a250-b7a9be601e22"

ADMIN_NAME = "Ashish Kori"
ADMIN_EMAIL = "ashishjnv192@gmail.com"


def bootstrap_admin():
    password = getpass("Enter admin password (minimum 12 characters): ")
    confirm_password = getpass("Confirm admin password: ")

    if password != confirm_password:
        print("Error: Passwords do not match.")
        return

    if len(password) < 12:
        print("Error: Password must contain at least 12 characters.")
        return

    db = SessionLocal()

    try:
        hospital = db.get(Hospital, HOSPITAL_ID)

        if hospital is None or not hospital.is_active:
            print("Error: Hospital does not exist or is inactive.")
            return

        existing_user = db.scalar(
            select(User).where(User.email.ilike(ADMIN_EMAIL))
        )

        if existing_user:
            print("Error: An account with this email already exists.")
            return

        role = db.scalar(
            select(Role).where(Role.name == "SUPER_ADMIN")
        )

        if role is None:
            print("Error: SUPER_ADMIN role not found. Run seed_rbac.py first.")
            return

        if role.scope != "platform":
            print("Error: SUPER_ADMIN role must have platform scope.")
            return

        admin = User(
            hospital_id=hospital.id,
            name=ADMIN_NAME,
            email=ADMIN_EMAIL.lower(),
            password_hash=hash_password(password),
            is_active=True,
        )

        db.add(admin)
        db.flush()

        assignment = UserRole(
            user_id=admin.id,
            role_id=role.id,
        )

        db.add(assignment)
        db.commit()

        print("\nSUPER_ADMIN created successfully.")
        print(f"User ID: {admin.id}")
        print(f"Email: {admin.email}")
        print(f"Hospital: {hospital.name}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    bootstrap_admin()
