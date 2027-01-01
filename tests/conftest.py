
import os

import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash


# Dedicated credentials for automated tests only.
TEST_ADMIN_USERNAME = "test-admin"
TEST_ADMIN_PASSWORD = "IncidentMemory-Test-Only-Password-2027!"

# Set environment variables before backend.main is imported by test modules.
os.environ["ADMIN_USERNAME"] = TEST_ADMIN_USERNAME
os.environ["ADMIN_PASSWORD_HASH"] = (
    PasswordHash.recommended().hash(TEST_ADMIN_PASSWORD)
)
os.environ["SESSION_SECRET"] = (
    "incidentmemory-test-session-secret-2027-01"
)
os.environ["SESSION_MAX_AGE_SECONDS"] = "1800"
os.environ["COOKIE_SECURE"] = "false"


@pytest.fixture
def authenticate_client():
    def authenticate(client: TestClient):
        response = client.post(
            "/auth/login",
            json={
                "username": TEST_ADMIN_USERNAME,
                "password": TEST_ADMIN_PASSWORD,
            },
        )

        assert response.status_code == 200, (
            f"Test authentication failed: {response.text}"
        )
        csrf_token = response.json()["csrf_token"]
        client.headers.update({
            "X-CSRF-Token": csrf_token
        })

        return client

    return authenticate
