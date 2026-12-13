
from datetime import datetime, timezone
from uuid import uuid4

from app.models.audit_log import AuditLog
from app.models.hospital import Hospital
from app.models.role import Role
from app.models.permission import Permission
from app.models.user import User
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission
from app.core.security import hash_password


def create_audit_test_user(
    db_session,
    email,
    role_name,
    permissions,
):
    hospital = Hospital(
        name=f"Audit Hospital {role_name}",
        code=f"AUD-{uuid4().hex[:10]}",
        is_active=True,
    )
    db_session.add(hospital)
    db_session.flush()

    user = User(
        hospital_id=hospital.id,
        name=f"{role_name} User",
        email=email,
        password_hash=hash_password("AuditPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    role = db_session.scalar(
        db_session.query(Role)
        .filter(Role.name == role_name)
        .statement
    )

    if role is None:
        role = Role(
            name=role_name,
            scope="platform" if "PLATFORM" in role_name else "hospital",
            description="Audit test role",
        )
        db_session.add(role)
        db_session.flush()

    db_session.add(
        UserRole(user_id=user.id, role_id=role.id)
    )

    for permission_key in permissions:
        permission = db_session.query(Permission).filter(
            Permission.permission_key == permission_key
        ).first()

        if permission is None:
            permission = Permission(
                permission_key=permission_key,
                description="Audit test permission",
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
    return user, hospital


def login_and_get_token(client, email):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "AuditPassword123!",
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def create_audit_record(
    db_session,
    hospital_id,
    actor_user_id,
    action,
):
    record = AuditLog(
        hospital_id=hospital_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type="TEST",
        resource_id=str(uuid4()),
        status="SUCCESS",
        details={"test_record": True},
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(record)
    db_session.flush()
    return record


def test_hospital_user_can_see_own_audit_logs(
    client,
    db_session,
):
    user, hospital = create_audit_test_user(
        db_session,
        "audit_own@example.com",
        "AUDIT_OWN_HOSPITAL",
        ["audit:read"],
    )

    own_log = create_audit_record(
        db_session,
        hospital.id,
        user.id,
        "OWN_HOSPITAL_EVENT",
    )

    token = login_and_get_token(client, user.email)

    response = client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json()["items"]
    }

    assert str(own_log.id) in returned_ids


def test_hospital_user_cannot_see_another_hospital_audit_logs(
    client,
    db_session,
):
    user_a, hospital_a = create_audit_test_user(
        db_session,
        "audit_tenant_a@example.com",
        "AUDIT_TENANT_A",
        ["audit:read"],
    )

    user_b, hospital_b = create_audit_test_user(
        db_session,
        "audit_tenant_b@example.com",
        "AUDIT_TENANT_B",
        ["audit:read"],
    )

    own_log = create_audit_record(
        db_session,
        hospital_a.id,
        user_a.id,
        "TENANT_A_EVENT",
    )

    foreign_log = create_audit_record(
        db_session,
        hospital_b.id,
        user_b.id,
        "TENANT_B_EVENT",
    )

    token = login_and_get_token(client, user_a.email)

    response = client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json()["items"]
    }

    assert str(own_log.id) in returned_ids
    assert str(foreign_log.id) not in returned_ids


def test_hospital_user_cannot_bypass_audit_tenant_filter(
    client,
    db_session,
):
    user_a, hospital_a = create_audit_test_user(
        db_session,
        "audit_bypass_a@example.com",
        "AUDIT_BYPASS_A",
        ["audit:read"],
    )

    user_b, hospital_b = create_audit_test_user(
        db_session,
        "audit_bypass_b@example.com",
        "AUDIT_BYPASS_B",
        ["audit:read"],
    )

    foreign_log = create_audit_record(
        db_session,
        hospital_b.id,
        user_b.id,
        "FOREIGN_EVENT",
    )

    token = login_and_get_token(client, user_a.email)

    response = client.get(
        f"/api/v1/audit-logs?hospital_id={hospital_b.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json()["items"]
    }

    assert str(foreign_log.id) not in returned_ids


def test_platform_admin_can_access_logs_across_hospitals(
    client,
    db_session,
):
    admin, admin_hospital = create_audit_test_user(
        db_session,
        "audit_platform@example.com",
        "AUDIT_PLATFORM_ADMIN",
        ["audit:read", "platform:manage"],
    )

    other_hospital = Hospital(
        name="Other Audit Hospital",
        code=f"AUD-OTHER-{uuid4().hex[:8]}",
        is_active=True,
    )
    db_session.add(other_hospital)
    db_session.flush()

    own_log = create_audit_record(
        db_session,
        admin_hospital.id,
        admin.id,
        "PLATFORM_HOSPITAL_EVENT",
    )

    other_log = create_audit_record(
        db_session,
        other_hospital.id,
        None,
        "OTHER_HOSPITAL_EVENT",
    )

    token = login_and_get_token(client, admin.email)

    response = client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json()["items"]
    }

    assert str(own_log.id) in returned_ids
    assert str(other_log.id) in returned_ids
