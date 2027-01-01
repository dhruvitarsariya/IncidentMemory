import pytest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base
from backend.api.logs import get_db
from backend.models.log_model import LogEntry


@pytest.fixture
def client(authenticate_client):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        authenticate_client(test_client)
    yield test_client, TestingSessionLocal

    app.dependency_overrides.pop(get_db, None)
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_receive_log_stores_log_successfully(client):
    test_client, TestingSessionLocal = client

    event_id = str(uuid4())

    payload = {
        "event_id": event_id,
        "timestamp": "2027-01-01T10:00:00",
        "service": "payment-service",
        "level": "ERROR",
        "message": "Payment processing failed",
        "source": "test-monitor"
    }

    response = test_client.post("/logs", json=payload)

    assert response.status_code == 200

    result = response.json()

    assert result["message"] == "Log stored successfully"
    assert result["log_id"] is not None
    assert result["duplicate"] is False

    db = TestingSessionLocal()
    stored_log = db.query(LogEntry).first()

    assert stored_log is not None
    assert stored_log.event_id == event_id
    assert stored_log.service == "payment-service"
    assert stored_log.level == "ERROR"
    assert stored_log.source == "test-monitor"

    db.close()


def test_receive_log_rejects_invalid_level(client):
    test_client, _ = client

    payload = {
        "event_id": str(uuid4()),
        "timestamp": "2027-01-01T10:00:00",
        "service": "payment-service",
        "level": "INVALID",
        "message": "Test invalid log",
        "source": "test-monitor"
    }

    response = test_client.post("/logs", json=payload)

    assert response.status_code == 422


def test_receive_log_rejects_empty_service(client):
    test_client, _ = client

    payload = {
        "event_id": str(uuid4()),
        "timestamp": "2027-01-01T10:00:00",
        "service": "",
        "level": "INFO",
        "message": "Test empty service",
        "source": "test-monitor"
    }

    response = test_client.post("/logs", json=payload)

    assert response.status_code == 422


def test_receive_log_prevents_duplicate_event_id(client):
    test_client, TestingSessionLocal = client

    event_id = str(uuid4())

    payload = {
        "event_id": event_id,
        "timestamp": "2027-01-01T10:00:00",
        "service": "payment-service",
        "level": "ERROR",
        "message": "Payment processing failed",
        "source": "test-monitor"
    }

    first_response = test_client.post("/logs", json=payload)
    second_response = test_client.post("/logs", json=payload)

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert first_response.json()["duplicate"] is False
    assert second_response.json()["duplicate"] is True

    assert (
        first_response.json()["log_id"]
        == second_response.json()["log_id"]
    )

    db = TestingSessionLocal()

    assert db.query(LogEntry).count() == 1

    db.close()