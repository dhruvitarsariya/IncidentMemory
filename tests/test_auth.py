
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.auth import SESSION_COOKIE_NAME


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def login(client):
    return client.post(
        "/auth/login",
        json={
            "username": "test-admin",
            "password": "IncidentMemory-Test-Only-Password-2027!",
        },
    )


def test_login_success(client):
    response = login(client)
    assert response.status_code == 200, response.text
    assert response.json()["message"] == "Login successful."
    assert response.json()["csrf_token"]

    cookie = response.headers.get("set-cookie", "")
    assert SESSION_COOKIE_NAME in cookie
    assert "httponly" in cookie.lower()


def test_login_invalid_password(client):
    response = client.post(
        "/auth/login",
        json={
            "username": "test-admin",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_authenticated_session(client):
    login_response = login(client)
    assert login_response.status_code == 200

    response = client.get("/auth/session")

    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert response.json()["username"] == "test-admin"
    assert response.json()["csrf_token"]


def test_session_without_login(client):
    response = client.get("/auth/session")

    assert response.status_code == 401


def test_write_request_without_csrf_token(client):
    login_response = login(client)
    assert login_response.status_code == 200

    response = client.post(
        "/logs",
        json={
            "event_id": "auth-test-event",
            "timestamp": "2027-01-01T10:00:00",
            "service": "payment-service",
            "level": "ERROR",
            "message": "Authentication test",
            "source": "test",
        },
    )

    assert response.status_code == 403


def test_write_request_with_invalid_csrf_token(client):
    login_response = login(client)
    assert login_response.status_code == 200

    client.headers.update({"X-CSRF-Token": "invalid-token"})

    response = client.post(
        "/logs",
        json={
            "event_id": "auth-test-event-2",
            "timestamp": "2027-01-01T10:00:00",
            "service": "payment-service",
            "level": "ERROR",
            "message": "Authentication test",
            "source": "test",
        },
    )

    assert response.status_code == 403


def test_write_request_with_valid_csrf_token(client):
    login_response = login(client)
    assert login_response.status_code == 200

    csrf_token = login_response.json()["csrf_token"]
    client.headers.update({"X-CSRF-Token": csrf_token})

    response = client.post(
        "/logs",
        json={
            "event_id": "8f4e2a10-7b3c-4d91-a6e5-2c8f0b1d9a73",
            "timestamp": "2027-01-01T10:00:00",
            "service": "payment-service",
            "level": "ERROR",
            "message": "Authentication test",
            "source": "test",
        },
    )

    assert response.status_code == 200, f"Response: {response.text}"


def test_logout(client):
    login_response = login(client)
    assert login_response.status_code == 200

    csrf_token = login_response.json()["csrf_token"]
    client.headers.update({"X-CSRF-Token": csrf_token})

    response = client.post("/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Logout successful."

    session_response = client.get("/auth/session")
    assert session_response.status_code == 401
