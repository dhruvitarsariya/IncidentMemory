
import pytest
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base
from backend.api.incidents import get_db
from backend.models.incident_model import Incident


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


def test_incident_history_calculates_recurrence(client):
    test_client, TestingSessionLocal = client

    db = TestingSessionLocal()

    historical_data = [
        ("OPEN", datetime(2026, 1, 1, 9, 0)),
        ("RESOLVED", datetime(2026, 1, 1, 10, 0)),
        ("INVESTIGATING", datetime(2026, 1, 1, 12, 0)),
    ]

    for status, detected_at in historical_data:
        db.add(
            Incident(
                title="Historical log spike",
                service="payment-service",
                severity="HIGH",
                anomaly_type="LOG_VOLUME_SPIKE",
                description="Historical test incident",
                detected_at=detected_at,
                status=status
            )
        )

    current_incident = Incident(
        title="Current log spike",
        service="payment-service",
        severity="HIGH",
        anomaly_type="LOG_VOLUME_SPIKE",
        description="Current test incident",
        detected_at=datetime(2026, 1, 1, 13, 0),
        status="OPEN"
    )

    db.add(current_incident)
    db.commit()
    current_id = current_incident.id
    db.close()

    response = test_client.get(
        f"/incidents/{current_id}/history"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["historical_match_count"] == 3
    assert result["average_recurrence_interval_minutes"] == 90

    assert result["historical_status_summary"] == {
        "OPEN": 1,
        "INVESTIGATING": 1,
        "RESOLVED": 1
    }

    assert result["causation_confirmed"] is False


def test_incident_history_returns_404_for_missing_incident(client):
    test_client, _ = client

    response = test_client.get("/incidents/99999/history")

    assert response.status_code == 404
