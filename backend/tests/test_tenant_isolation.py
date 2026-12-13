
from sqlalchemy import select

from app.models.user import User
from app.models.hospital import Hospital
from app.models.role import Role
from app.models.permission import Permission
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission
from app.core.security import hash_password


def create_tenant_test_user(
    db_session,
    email,
    role_name,
    permission_key,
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
        password_hash=hash_password("TenantPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    role = db_session.scalar(
        select(Role).where(Role.name == role_name)
    )

    if role is None:
        role = Role(
            name=role_name,
            scope="hospital",
            description="Tenant isolation test role",
        )
        db_session.add(role)
        db_session.flush()

    permission = db_session.scalar(
        select(Permission).where(
            Permission.permission_key == permission_key
        )
    )

    if permission is None:
        permission = Permission(
            permission_key=permission_key,
            description="Tenant isolation test permission",
        )
        db_session.add(permission)
        db_session.flush()

    db_session.add(
        UserRole(user_id=user.id, role_id=role.id)
    )

    db_session.add(
        RolePermission(
            role_id=role.id,
            permission_id=permission.id,
        )
    )

    db_session.flush()
    return user


def login_and_get_token(client, email):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "TenantPassword123!",
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_hospital_user_cannot_get_another_hospital_user(
    client,
    db_session,
):
    hospital_a_user = create_tenant_test_user(
        db_session,
        "tenant_a@example.com",
        "TENANT_A_ADMIN",
        "users:manage",
    )

    hospital_b = Hospital(
        name="Tenant B Hospital",
        code="TENANT-B",
        is_active=True,
    )
    db_session.add(hospital_b)
    db_session.flush()

    hospital_b_user = User(
        hospital_id=hospital_b.id,
        name="Tenant B User",
        email="tenant_b@example.com",
        password_hash=hash_password("TenantPassword123!"),
        is_active=True,
    )
    db_session.add(hospital_b_user)
    db_session.flush()

    token = login_and_get_token(client, hospital_a_user.email)

    response = client.get(
        f"/api/v1/users/{hospital_b_user.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_hospital_user_cannot_update_another_hospital_user(
    client,
    db_session,
):
    hospital_a_user = create_tenant_test_user(
        db_session,
        "tenant_a_update@example.com",
        "TENANT_A_UPDATE_ADMIN",
        "users:manage",
    )

    hospital_b = Hospital(
        name="Tenant B Update Hospital",
        code="TENANT-B-UPDATE",
        is_active=True,
    )
    db_session.add(hospital_b)
    db_session.flush()

    hospital_b_user = User(
        hospital_id=hospital_b.id,
        name="Original Tenant B User",
        email="tenant_b_update@example.com",
        password_hash=hash_password("TenantPassword123!"),
        is_active=True,
    )
    db_session.add(hospital_b_user)
    db_session.flush()

    token = login_and_get_token(client, hospital_a_user.email)

    response = client.patch(
        f"/api/v1/users/{hospital_b_user.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Unauthorized Change"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"

    db_session.refresh(hospital_b_user)
    assert hospital_b_user.name == "Original Tenant B User"


def test_hospital_user_cannot_get_another_hospital_details(
    client,
    db_session,
):
    hospital_a_user = create_tenant_test_user(
        db_session,
        "tenant_a_hospital@example.com",
        "TENANT_A_HOSPITAL_USER",
        "users:manage",
    )

    hospital_b = Hospital(
        name="Tenant B Details Hospital",
        code="TENANT-B-DETAILS",
        is_active=True,
    )
    db_session.add(hospital_b)
    db_session.flush()

    token = login_and_get_token(client, hospital_a_user.email)

    response = client.get(
        f"/api/v1/hospitals/{hospital_b.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this hospital"
    )


def test_hospital_user_list_contains_only_own_hospital_users(
    client,
    db_session,
):
    hospital_a_user = create_tenant_test_user(
        db_session,
        "tenant_a_list@example.com",
        "TENANT_A_LIST_ADMIN",
        "users:manage",
    )

    hospital_b = Hospital(
        name="Tenant B List Hospital",
        code="TENANT-B-LIST",
        is_active=True,
    )
    db_session.add(hospital_b)
    db_session.flush()

    hospital_b_user = User(
        hospital_id=hospital_b.id,
        name="Tenant B List User",
        email="tenant_b_list@example.com",
        password_hash=hash_password("TenantPassword123!"),
        is_active=True,
    )
    db_session.add(hospital_b_user)
    db_session.flush()

    token = login_and_get_token(client, hospital_a_user.email)

    response = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    returned_user_ids = {
        user["id"] for user in response.json()
    }

    assert str(hospital_a_user.id) in returned_user_ids
    assert str(hospital_b_user.id) not in returned_user_ids
