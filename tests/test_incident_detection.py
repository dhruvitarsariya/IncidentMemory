
from datetime import datetime
from backend.models.alert_model import AlertRule, AlertEvent

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend.main import app
from backend.api.incidents import get_db
from backend.models.incident_model import Incident
from backend.api.alerts import get_db as get_alert_db


@pytest.fixture
def client(authenticate_client):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_alert_db] = override_get_db

    with TestClient(app) as test_client:
         authenticate_client(test_client)
    yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def fake_anomaly_detection(db, threshold):
    return {
        "total_services_analyzed": 1,
        "services": [
            {
                "service": "payment-service",
                "status": "ANOMALY_DETECTED",
                "historical_average": 10,
                "anomalies": [
                    {
                        "total_logs": 50,
                        "hour": "2027-01-01 14:00:00",
                        "z_score": 5.5,
                    }
                ],
            }
        ],
    }


def test_detect_and_create_incident(client, monkeypatch):
    from backend.api import incidents

    monkeypatch.setattr(
        incidents,
        "detect_service_anomalies",
        fake_anomaly_detection,
    )

    response = client.post("/incidents/detect-and-create")

    assert response.status_code == 200

    data = response.json()

    assert data["new_incidents_created"] == 1
    assert data["existing_incidents_skipped"] == 0

    incidents_response = client.get("/incidents")

    assert incidents_response.status_code == 200
    assert incidents_response.json()["total_incidents"] == 1

    created = incidents_response.json()["incidents"][0]

    assert created["service"] == "payment-service"
    assert created["anomaly_type"] == "LOG_VOLUME_SPIKE"


def test_duplicate_incident_is_not_created(client, monkeypatch):
    from backend.api import incidents

    monkeypatch.setattr(
        incidents,
        "detect_service_anomalies",
        fake_anomaly_detection,
    )

    first_response = client.post("/incidents/detect-and-create")
    second_response = client.post("/incidents/detect-and-create")

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert first_response.json()["new_incidents_created"] == 1
    assert second_response.json()["new_incidents_created"] == 0
    assert second_response.json()["existing_incidents_skipped"] == 1

    incidents_response = client.get("/incidents")

    assert incidents_response.json()["total_incidents"] == 1
def test_incident_creation_triggers_matching_alert(client, monkeypatch):
    from backend.api import incidents

    monkeypatch.setattr(
        incidents,
        "detect_service_anomalies",
        fake_anomaly_detection,
    )

    # Create a matching alert rule.
    rule_response = client.post(
        "/alerts/rules",
        json={
            "name": "Payment high severity alert",
            "severity": "HIGH",
            "service": "payment-service",
            "anomaly_type": "LOG_VOLUME_SPIKE",
            "enabled": True,
        },
    )

    assert rule_response.status_code == 201

    response = client.post("/incidents/detect-and-create")

    assert response.status_code == 200

    data = response.json()

    assert data["new_incidents_created"] == 1

    alert_evaluation = data["created_incidents"][0]["alert_evaluation"]

    assert alert_evaluation["evaluated_rules"] == 1
    assert alert_evaluation["triggered_count"] == 1
    assert alert_evaluation["triggered_events"][0]["processing_status"] == "PENDING"

    events_response = client.get("/alerts/events")

    assert events_response.status_code == 200
    assert events_response.json()["total_events"] == 1


def test_duplicate_incident_does_not_trigger_duplicate_alert(client, monkeypatch):
    from backend.api import incidents

    monkeypatch.setattr(
        incidents,
        "detect_service_anomalies",
        fake_anomaly_detection,
    )

    client.post(
        "/alerts/rules",
        json={
            "name": "Payment alert",
            "severity": "HIGH",
            "service": "payment-service",
            "anomaly_type": "LOG_VOLUME_SPIKE",
            "enabled": True,
        },
    )

    first_response = client.post("/incidents/detect-and-create")
    second_response = client.post("/incidents/detect-and-create")

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert first_response.json()["new_incidents_created"] == 1
    assert second_response.json()["new_incidents_created"] == 0

    events_response = client.get("/alerts/events")

    assert events_response.status_code == 200
    assert events_response.json()["total_events"] == 1