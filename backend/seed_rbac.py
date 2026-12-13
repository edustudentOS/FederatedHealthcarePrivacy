from sqlalchemy import select

from app.database import SessionLocal
from app.models import Role, Permission, RolePermission


ROLES = {
    "SUPER_ADMIN": {
        "scope": "platform",
        "description": "Platform-wide administrator",
    },
    "HOSPITAL_ADMIN": {
        "scope": "hospital",
        "description": "Manages users and operations within one hospital",
    },
    "DOCTOR": {
        "scope": "hospital",
        "description": "Authorized clinical user",
    },
    "DATA_ANALYST": {
        "scope": "hospital",
        "description": "Accesses approved hospital analytics",
    },
    "HOSPITAL_IT_ADMIN": {
        "scope": "hospital",
        "description": "Manages hospital technical configuration",
    },
}


PERMISSIONS = {
    "hospital:manage": "Manage hospital settings",
    "users:manage": "Create and manage hospital users",
    "roles:assign_hospital": "Assign approved hospital-scoped roles",
    "patients:read": "Read authorized patient records",
    "readmissions:review": "Review readmission-related information",
    "analytics:read": "View approved analytics",
    "research:manage": "Register research datasets and draft experiments",
    "federation:manage": "Manage hospital federated-learning configuration",
    "federated_metrics:read": "View federated-learning metrics",
    "system_config:manage": "Manage technical system configuration",
    "audit:read": "Read audit logs",
    "platform:manage": "Manage platform-wide settings and hospitals",
}


ROLE_PERMISSIONS = {
    "SUPER_ADMIN": list(PERMISSIONS.keys()),

    "HOSPITAL_ADMIN": [
        "hospital:manage",
        "users:manage",
        "roles:assign_hospital",
        "analytics:read",
        "audit:read",
    ],

    "DOCTOR": [
        "patients:read",
        "readmissions:review",
    ],

    "DATA_ANALYST": [
        "analytics:read",
        "federated_metrics:read",
        "research:manage",
    ],

    "HOSPITAL_IT_ADMIN": [
        "federation:manage",
        "federated_metrics:read",
        "system_config:manage",
        "audit:read",
    ],
}


def seed():
    db = SessionLocal()

    try:
        permission_objects = {}

        # Create permissions if they do not exist.
        for key, description in PERMISSIONS.items():
            permission = db.scalar(
                select(Permission).where(
                    Permission.permission_key == key
                )
            )

            if permission is None:
                permission = Permission(
                    permission_key=key,
                    description=description,
                )
                db.add(permission)

            permission_objects[key] = permission

        db.flush()

        role_objects = {}

        # Create roles if they do not exist.
        for name, details in ROLES.items():
            role = db.scalar(
                select(Role).where(Role.name == name)
            )

            if role is None:
                role = Role(
                    name=name,
                    scope=details["scope"],
                    description=details["description"],
                )
                db.add(role)
            elif role.scope != details["scope"]:
                raise ValueError(
                    f"Incorrect scope for existing role: {name}"
                )

            role_objects[name] = role

        db.flush()

        # Assign permissions to roles without duplicates.
        for role_name, permission_keys in ROLE_PERMISSIONS.items():
            role = role_objects[role_name]

            for permission_key in permission_keys:
                permission = permission_objects[permission_key]

                existing = db.get(
                    RolePermission,
                    (role.id, permission.id),
                )

                if existing is None:
                    db.add(
                        RolePermission(
                            role_id=role.id,
                            permission_id=permission.id,
                        )
                    )

        db.commit()

        print("RBAC seed completed successfully.")
        print(f"Roles: {len(ROLES)}")
        print(f"Permissions: {len(PERMISSIONS)}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed()
