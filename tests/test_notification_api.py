
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base
from backend.api.alerts import get_db
from backend.models.alert_model import AlertRule, AlertEvent
from backend.models.incident_model import Incident


@pytest.fixture
def test_environment(authenticate_client):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)
    authenticate_client(client)

    yield client, TestingSessionLocal

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def create_notification(db, status="PENDING"):
    rule = AlertRule(
        name=f"Test alert rule {datetime.now(timezone.utc).timestamp()}",
        severity="HIGH",
        service="payment-service",
        anomaly_type="LOG_VOLUME_SPIKE",
        enabled=True
    )

    db.add(rule)
    db.commit()
    db.refresh(rule)

    incident = Incident(
        title="Test incident",
        service="payment-service",
        severity="HIGH",
        anomaly_type="LOG_VOLUME_SPIKE",
        description="Test incident",
        detected_at=datetime.now(timezone.utc),
        status="OPEN"
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    event = AlertEvent(
        rule_id=rule.id,
        incident_id=incident.id,
        processing_status=status
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    notification_id = event.id
    db.close()

    return notification_id


def test_get_notifications(test_environment):
    client, TestingSessionLocal = test_environment

    db = TestingSessionLocal()
    create_notification(db)
    db.close()

    response = client.get("/notifications")

    assert response.status_code == 200

    data = response.json()

    assert data["total_notifications"] == 1
    assert data["unread_count"] == 1
    assert data["notifications"][0]["status"] == "PENDING"
    assert data["notifications"][0]["incident_title"] == "Test incident"


def test_get_unread_notifications_only(test_environment):
    client, TestingSessionLocal = test_environment

    db = TestingSessionLocal()
    create_notification(db, "PENDING")
    create_notification(db, "READ")
    db.close()

    response = client.get("/notifications?unread_only=true")

    assert response.status_code == 200

    data = response.json()

    assert data["total_notifications"] == 1
    assert data["unread_count"] == 1
    assert data["notifications"][0]["status"] == "PENDING"


def test_mark_notification_as_read(test_environment):
    client, TestingSessionLocal = test_environment

    db = TestingSessionLocal()
    notification_id = create_notification(db)
    db.close()

    response = client.patch(
        f"/notifications/{notification_id}/read"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "READ"
    assert data["already_read"] is False
    assert data["read_at"] is not None


def test_mark_notification_as_read_is_idempotent(test_environment):
    client, TestingSessionLocal = test_environment

    db = TestingSessionLocal()
    notification_id = create_notification(db)
    db.close()

    first_response = client.patch(
        f"/notifications/{notification_id}/read"
    )

    second_response = client.patch(
        f"/notifications/{notification_id}/read"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert second_response.json()["already_read"] is True

    assert (
        second_response.json()["read_at"]
        == first_response.json()["read_at"]
    )


def test_missing_notification_returns_404(test_environment):
    client, TestingSessionLocal = test_environment

    response = client.patch("/notifications/999999/read")

    assert response.status_code == 404
