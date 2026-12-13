from sqlalchemy import select
from app.models.user import User
from app.models.hospital import Hospital
from app.models.role import Role
from app.models.permission import Permission
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission
from app.core.security import hash_password


def create_rbac_test_user(
    db_session,
    email,
    role_name,
    permission_key=None,
):
    hospital = Hospital(
        name=f"Hospital for {role_name}",
        code=f"HOSP-{role_name}",
        is_active=True,
    )
    db_session.add(hospital)
    db_session.flush()

    user = User(
        hospital_id=hospital.id,
        name=f"{role_name} User",
        email=email,
        password_hash=hash_password("RbacPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    role = Role(
        name=role_name,
        scope="hospital",
        description="RBAC test role",
    )
    db_session.add(role)
    db_session.flush()

    db_session.add(
        UserRole(
            user_id=user.id,
            role_id=role.id,
        )
    )

    if permission_key:
        permission = db_session.scalar(
            select(Permission).where(
                Permission.permission_key == permission_key
            )
        )

        if permission is None:
            permission = Permission(
                permission_key=permission_key,
                description="RBAC test permission",
            )
            db_session.add(permission)
            db_session.flush()

        db_session.add(
            RolePermission(
                role_id=role.id,
                permission_id=permission.id,
            )
        )

    db_session.flush()
    return user

def test_user_with_audit_permission_can_access_audit_logs(
    client,
    db_session,
):
    user = create_rbac_test_user(
        db_session,
        "rbac_allowed@example.com",
        "TEST_AUDIT_ALLOWED",
        "audit:read",
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": user.email,
            "password": "RbacPassword123!",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


def test_user_without_audit_permission_is_forbidden(
    client,
    db_session,
):
    user = create_rbac_test_user(
        db_session,
        "rbac_denied@example.com",
        "TEST_AUDIT_DENIED",
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": user.email,
            "password": "RbacPassword123!",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Permission required: audit:read"
    )


def test_unauthenticated_user_cannot_access_audit_logs(client):
    response = client.get("/api/v1/audit-logs")

    assert response.status_code == 401