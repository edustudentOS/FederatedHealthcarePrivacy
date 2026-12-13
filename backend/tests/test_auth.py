from app.models.user import User
from app.models.hospital import Hospital
from app.core.security import hash_password


def test_login_with_valid_credentials(client, db_session):
    hospital = Hospital(
        name="Test Hospital",
        code="TEST-HOSP-001",
        is_active=True,
    )
    db_session.add(hospital)
    db_session.flush()

    user = User(
        hospital_id=hospital.id,
        name="Test User",
        email="testuser@example.com",
        password_hash=hash_password("TestPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "testuser@example.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]
    
    
def test_login_endpoint_exists(client):
    response = client.post("/api/v1/auth/login", json={})

    assert response.status_code == 422

def test_login_with_invalid_credentials(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown_user@example.com",
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"

def test_refresh_token_rotation(client, db_session):
    hospital = Hospital(
        name="Refresh Test Hospital",
        code="TEST-REFRESH-001",
        is_active=True,
    )
    db_session.add(hospital)
    db_session.flush()

    user = User(
        hospital_id=hospital.id,
        name="Refresh Test User",
        email="refreshuser@example.com",
        password_hash=hash_password("RefreshPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "refreshuser@example.com",
            "password": "RefreshPassword123!",
        },
    )

    assert login_response.status_code == 200

    old_refresh_token = login_response.json()["refresh_token"]

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert refresh_response.status_code == 200

    new_refresh_token = refresh_response.json()["refresh_token"]

    assert new_refresh_token
    assert new_refresh_token != old_refresh_token
    assert refresh_response.json()["access_token"]

def test_reused_refresh_token_is_rejected(client, db_session):
    hospital = Hospital(
        name="Replay Test Hospital",
        code="TEST-REPLAY-001",
        is_active=True,
    )
    db_session.add(hospital)
    db_session.flush()

    user = User(
        hospital_id=hospital.id,
        name="Replay Test User",
        email="replayuser@example.com",
        password_hash=hash_password("ReplayPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "replayuser@example.com",
            "password": "ReplayPassword123!",
        },
    )

    assert login_response.status_code == 200

    old_token = login_response.json()["refresh_token"]

    first_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_token},
    )

    assert first_refresh.status_code == 200

    second_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_token},
    )

    assert second_refresh.status_code == 401
    assert second_refresh.json()["detail"] == (
        "Invalid, expired, or revoked refresh token"
    )

def test_logout_revokes_refresh_token(client, db_session):
    hospital = Hospital(
        name="Logout Test Hospital",
        code="TEST-LOGOUT-001",
        is_active=True,
    )
    db_session.add(hospital)
    db_session.flush()

    user = User(
        hospital_id=hospital.id,
        name="Logout Test User",
        email="logoutuser@example.com",
        password_hash=hash_password("LogoutPassword123!"),
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "logoutuser@example.com",
            "password": "LogoutPassword123!",
        },
    )

    assert login_response.status_code == 200
    refresh_token = login_response.json()["refresh_token"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )

    assert logout_response.status_code == 200

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )

    assert refresh_response.status_code == 401