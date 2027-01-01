
import pytest

from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base
from backend.api.incidents import get_db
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

    db = TestingSessionLocal()

    incident = Incident(
        title="Test incident",
        service="payment-service",
        severity="HIGH",
        anomaly_type="LOG_VOLUME_SPIKE",
        description="Test incident description",
        detected_at=datetime.now(timezone.utc),
        status="OPEN"
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    incident_id = incident.id

    db.close()

    yield client, TestingSessionLocal, incident_id

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_open_to_investigating_records_acknowledged_at(test_environment):

    client, TestingSessionLocal, incident_id = test_environment

    response = client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "INVESTIGATING"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["current_status"] == "INVESTIGATING"
    assert data["acknowledged_at"] is not None
    assert data["resolved_at"] is None


def test_investigating_to_resolved_records_resolved_at(test_environment):

    client, TestingSessionLocal, incident_id = test_environment

    client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "INVESTIGATING"}
    )

    response = client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "RESOLVED"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["current_status"] == "RESOLVED"
    assert data["acknowledged_at"] is not None
    assert data["resolved_at"] is not None


def test_resolved_to_open_clears_lifecycle_timestamps(test_environment):

    client, TestingSessionLocal, incident_id = test_environment

    client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "INVESTIGATING"}
    )

    client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "RESOLVED"}
    )

    response = client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "OPEN"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["current_status"] == "OPEN"
    assert data["acknowledged_at"] is None
    assert data["resolved_at"] is None


def test_invalid_status_transition_returns_409(test_environment):

    client, TestingSessionLocal, incident_id = test_environment

    response = client.patch(
        f"/incidents/{incident_id}/status",
        json={"status": "RESOLVED"}
    )

    assert response.status_code == 409


def test_missing_incident_returns_404(test_environment):

    client, TestingSessionLocal, incident_id = test_environment

    response = client.patch(
        "/incidents/999999/status",
        json={"status": "INVESTIGATING"}
    )

    assert response.status_code == 404


def test_incident_list_includes_lifecycle_timestamps(test_environment):

    client, TestingSessionLocal, incident_id = test_environment

    response = client.get("/incidents")

    assert response.status_code == 200

    incidents = response.json()["incidents"]

    incident_data = next(
        item for item in incidents
        if item["id"] == incident_id
    )

    assert "acknowledged_at" in incident_data
    assert "resolved_at" in incident_data
    assert incident_data["acknowledged_at"] is None
    assert incident_data["resolved_at"] is None
