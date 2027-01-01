
import pytest

from datetime import datetime, timezone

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


def create_test_rule(db, name="Test alert rule"):

    rule = AlertRule(
        name=name,
        severity="HIGH",
        service="payment-service",
        anomaly_type="LOG_VOLUME_SPIKE",
        enabled=True
    )

    db.add(rule)
    db.commit()
    db.refresh(rule)

    return rule


def test_create_alert_rule(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={
            "name": "Payment alert",
            "severity": "HIGH",
            "service": "payment-service",
            "anomaly_type": "LOG_VOLUME_SPIKE",
            "enabled": True
        }
    )

    assert response.status_code == 201

    data = response.json()["rule"]

    assert data["name"] == "Payment alert"
    assert data["severity"] == "HIGH"
    assert data["enabled"] is True


def test_create_alert_rule_with_optional_filters(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={
            "name": "All incidents rule"
        }
    )

    assert response.status_code == 201

    data = response.json()["rule"]

    assert data["severity"] is None
    assert data["service"] is None
    assert data["anomaly_type"] is None


def test_duplicate_alert_rule_returns_409(test_environment):

    client, TestingSessionLocal = test_environment

    payload = {"name": "Duplicate rule"}

    first = client.post("/alerts/rules", json=payload)
    second = client.post("/alerts/rules", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_invalid_severity_returns_422(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={
            "name": "Invalid severity rule",
            "severity": "CRITICAL"
        }
    )

    assert response.status_code == 422


def test_get_alert_rules(test_environment):

    client, TestingSessionLocal = test_environment

    client.post(
        "/alerts/rules",
        json={"name": "Rule one"}
    )

    client.post(
        "/alerts/rules",
        json={"name": "Rule two"}
    )

    response = client.get("/alerts/rules")

    assert response.status_code == 200
    assert response.json()["total_rules"] == 2


def test_get_single_alert_rule(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={"name": "Single rule"}
    )

    rule_id = response.json()["rule"]["id"]

    response = client.get(
        f"/alerts/rules/{rule_id}"
    )

    assert response.status_code == 200
    assert response.json()["rule"]["name"] == "Single rule"


def test_update_alert_rule(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={"name": "Old rule"}
    )

    rule_id = response.json()["rule"]["id"]

    response = client.put(
        f"/alerts/rules/{rule_id}",
        json={
            "name": "Updated rule",
            "severity": "MEDIUM",
            "service": "inventory-service",
            "anomaly_type": "LOG_VOLUME_SPIKE",
            "enabled": True
        }
    )

    assert response.status_code == 200
    assert response.json()["rule"]["name"] == "Updated rule"
    assert response.json()["rule"]["severity"] == "MEDIUM"


def test_enable_disable_alert_rule(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={"name": "Toggle rule"}
    )

    rule_id = response.json()["rule"]["id"]

    response = client.patch(
        f"/alerts/rules/{rule_id}/enabled",
        params={"enabled": False}
    )

    assert response.status_code == 200
    assert response.json()["enabled"] is False


def test_delete_alert_rule_without_events(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.post(
        "/alerts/rules",
        json={"name": "Delete rule"}
    )

    rule_id = response.json()["rule"]["id"]

    response = client.delete(
        f"/alerts/rules/{rule_id}"
    )

    assert response.status_code == 200

    check = client.get(
        f"/alerts/rules/{rule_id}"
    )

    assert check.status_code == 404


def test_delete_alert_rule_with_history_returns_409(test_environment):

    client, TestingSessionLocal = test_environment

    db = TestingSessionLocal()

    rule = create_test_rule(db)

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
        processing_status="PENDING"
    )

    db.add(event)
    db.commit()

    rule_id = rule.id
    db.close()

    response = client.delete(
        f"/alerts/rules/{rule_id}"
    )

    assert response.status_code == 409


def test_get_alert_events(test_environment):

    client, TestingSessionLocal = test_environment

    db = TestingSessionLocal()

    rule = create_test_rule(db)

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
        processing_status="PENDING"
    )

    db.add(event)
    db.commit()
    db.close()

    response = client.get("/alerts/events")

    assert response.status_code == 200
    assert response.json()["total_events"] == 1
    assert response.json()["events"][0]["processing_status"] == "PENDING"


def test_missing_alert_rule_returns_404(test_environment):

    client, TestingSessionLocal = test_environment

    response = client.get("/alerts/rules/999999")

    assert response.status_code == 404
