
import pytest

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base
from backend.api.correlation import get_db
from backend.models.incident_model import Incident
from backend.models.service_dependency_model import ServiceDependency


@pytest.fixture
def test_environment(authenticate_client):

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    db = TestingSessionLocal()

    try:
        db.add_all([
            ServiceDependency(
                service="correlation-test-payment-service",
                depends_on="correlation-test-inventory-service"
            ),
            ServiceDependency(
                service="correlation-test-inventory-service",
                depends_on="correlation-test-database-service"
            ),
            ServiceDependency(
                service="correlation-test-auth-service",
                depends_on="correlation-test-identity-provider"
            ),
            ServiceDependency(
                service="correlation-test-notification-service",
                depends_on="correlation-test-message-broker"
            )
        ])

        db.commit()

    finally:
        db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            authenticate_client(client)
            yield client, TestingSessionLocal

    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def add_test_incidents(SessionLocal):

    db = SessionLocal()

    incidents = [
        Incident(
            title="Payment failure",
            service="correlation-test-payment-service",
            severity="HIGH",
            anomaly_type="PAYMENT_FAILURE",
            description="Synthetic payment failure",
            detected_at=datetime(2026, 12, 29, 10, 0),
            status="OPEN",
            observed_value=25,
            baseline_value=3,
            z_score=7.2
        ),
        Incident(
            title="Inventory database timeout",
            service="correlation-test-inventory-service",
            severity="HIGH",
            anomaly_type="DATABASE_TIMEOUT",
            description="Synthetic database timeout",
            detected_at=datetime(2026, 12, 29, 10, 5),
            status="OPEN",
            observed_value=18,
            baseline_value=2,
            z_score=6.5
        ),
        Incident(
            title="Authentication failure",
            service="correlation-test-auth-service",
            severity="MEDIUM",
            anomaly_type="AUTH_FAILURE",
            description="Synthetic authentication failure",
            detected_at=datetime(2026, 12, 29, 10, 8),
            status="OPEN",
            observed_value=15,
            baseline_value=4,
            z_score=4.8
        )
    ]

    db.add_all(incidents)
    db.commit()
    db.close()


def test_investigation_finds_correlation_and_dependency(
    test_environment
):

    client, SessionLocal = test_environment

    add_test_incidents(SessionLocal)

    response = client.get(
        "/investigation/analyze",
        params={"time_window_minutes": 15}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "INVESTIGATION_COMPLETED"
    assert result["total_incidents_analyzed"] == 3
    assert result["correlation_groups_found"] == 1
    assert result["groups_with_dependency_evidence"] == 1
    assert result["root_cause_confirmed"] is False

    # Shared upstream dependency assertions
    assert result["total_shared_upstream_dependencies"] == 1

    shared = result["shared_upstream_dependencies"][0]

    assert shared["dependency"] == (
        "correlation-test-database-service"
    )

    assert shared["affected_services"] == [
        "correlation-test-inventory-service",
        "correlation-test-payment-service"
    ]

    assert shared["affected_service_count"] == 2

    group = result["investigation_groups"][0]

    assert group["shared_upstream_dependencies"] == (
        result["shared_upstream_dependencies"]
    )

    # Correlation and dependency assertions
    assert len(group["incident_ids"]) == 3
    assert len(group["dependency_evidence"]) == 1

    assert group["dependency_evidence"][0]["service"] == (
        "correlation-test-payment-service"
    )

    assert group["dependency_evidence"][0]["depends_on"] == (
        "correlation-test-inventory-service"
    )

    # Root cause assertions
    assert result["total_root_cause_hypotheses"] == 1

    hypothesis = group["root_cause_hypotheses"][0]

    assert hypothesis["candidate_service"] == (
        "correlation-test-inventory-service"
    )

    assert hypothesis["affected_service"] == (
        "correlation-test-payment-service"
    )

    assert hypothesis["candidate_score"] == 30

    assert hypothesis["temporal_assessment"] == "CONTRADICTING"

    assert result["root_cause_confirmed"] is False


def test_investigation_with_one_incident_finds_no_group(
    test_environment
):

    client, SessionLocal = test_environment

    db = SessionLocal()

    db.add(
        Incident(
            title="Single test incident",
            service="correlation-test-payment-service",
            severity="HIGH",
            anomaly_type="PAYMENT_FAILURE",
            description="Only one incident exists",
            detected_at=datetime(2026, 12, 29, 10, 0),
            status="OPEN",
            observed_value=10,
            baseline_value=2,
            z_score=4.0
        )
    )

    db.commit()
    db.close()

    response = client.get(
        "/investigation/analyze",
        params={"time_window_minutes": 15}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_incidents_analyzed"] == 1
    assert result["correlation_groups_found"] == 0
    assert result["groups_with_dependency_evidence"] == 0
    assert result["investigation_groups"] == []
    assert result["total_root_cause_hypotheses"] == 0


def test_investigation_supports_indirect_dependencies(
    test_environment
):

    client, SessionLocal = test_environment

    db = SessionLocal()

    incidents = [
        Incident(
            title="Database failure",
            service="correlation-test-database-service",
            severity="HIGH",
            anomaly_type="DATABASE_FAILURE",
            description="Synthetic database failure",
            detected_at=datetime(2026, 12, 29, 9, 58),
            status="OPEN",
            observed_value=30,
            baseline_value=5,
            z_score=6.0
        ),
        Incident(
            title="Payment failure",
            service="correlation-test-payment-service",
            severity="HIGH",
            anomaly_type="PAYMENT_FAILURE",
            description="First payment failure",
            detected_at=datetime(2026, 12, 29, 10, 0),
            status="OPEN",
            observed_value=25,
            baseline_value=3,
            z_score=7.2
        ),
        Incident(
            title="Inventory database timeout",
            service="correlation-test-inventory-service",
            severity="HIGH",
            anomaly_type="DATABASE_TIMEOUT",
            description="Synthetic database timeout",
            detected_at=datetime(2026, 12, 29, 10, 5),
            status="OPEN",
            observed_value=18,
            baseline_value=2,
            z_score=6.5
        ),
        Incident(
            title="Second payment failure",
            service="correlation-test-payment-service",
            severity="HIGH",
            anomaly_type="PAYMENT_FAILURE",
            description="Second payment failure",
            detected_at=datetime(2026, 12, 29, 10, 10),
            status="OPEN",
            observed_value=28,
            baseline_value=3,
            z_score=7.5
        )
    ]

    db.add_all(incidents)
    db.commit()
    db.close()

    response = client.get(
        "/investigation/analyze",
        params={"time_window_minutes": 15}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_incidents_analyzed"] == 4
    assert result["correlation_groups_found"] == 1

    hypotheses = result["root_cause_hypotheses"]

    assert len(hypotheses) == 3

    indirect_hypothesis = next(
        item for item in hypotheses
        if (
            item["candidate_service"]
            == "correlation-test-database-service"
            and
            item["affected_service"]
            == "correlation-test-payment-service"
        )
    )

    assert indirect_hypothesis["dependency_type"] == "INDIRECT"

    assert indirect_hypothesis["dependency_path"] == [
        "correlation-test-database-service",
        "correlation-test-inventory-service",
        "correlation-test-payment-service"
    ]

    assert indirect_hypothesis["temporal_assessment"] == (
        "SUPPORTING"
    )

    db = SessionLocal()

    payment_incidents = db.query(Incident).filter(
        Incident.service == "correlation-test-payment-service"
    ).all()

    assert len(payment_incidents) == 2

    db.close()
