import pytest

from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend.models import alert_model
from backend.models.alert_model import AlertRule, AlertEvent
from backend.models.incident_model import Incident
from backend.services.alerting_service import evaluate_alert_rules


@pytest.fixture
def db_session():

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

    yield db, incident

    db.close()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def create_rule(db, **kwargs):

    rule = AlertRule(
        name=kwargs.get("name", "Test rule"),
        severity=kwargs.get("severity"),
        service=kwargs.get("service"),
        anomaly_type=kwargs.get("anomaly_type"),
        enabled=kwargs.get("enabled", True)
    )

    db.add(rule)
    db.commit()
    db.refresh(rule)

    return rule


def test_matching_rule_creates_alert_event(db_session):

    db, incident = db_session

    create_rule(
        db,
        severity="HIGH",
        service="payment-service",
        anomaly_type="LOG_VOLUME_SPIKE"
    )

    result = evaluate_alert_rules(db, incident)

    assert result["evaluated_rules"] == 1
    assert result["triggered_count"] == 1

    event = db.query(AlertEvent).first()

    assert event is not None
    assert event.incident_id == incident.id
    assert event.processing_status == "PENDING"


def test_none_filters_match_any_value(db_session):

    db, incident = db_session

    create_rule(db)

    result = evaluate_alert_rules(db, incident)

    assert result["triggered_count"] == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("severity", "LOW"),
        ("service", "inventory-service"),
        ("anomaly_type", "CPU_USAGE_SPIKE")
    ]
)
def test_non_matching_rule_does_not_create_event(
    db_session,
    field,
    value
):

    db, incident = db_session

    create_rule(
        db,
        **{field: value}
    )

    result = evaluate_alert_rules(db, incident)

    assert result["triggered_count"] == 0
    assert db.query(AlertEvent).count() == 0


def test_disabled_rule_does_not_create_event(db_session):

    db, incident = db_session

    create_rule(
        db,
        enabled=False
    )

    result = evaluate_alert_rules(db, incident)

    assert result["evaluated_rules"] == 0
    assert result["triggered_count"] == 0


def test_multiple_matching_rules_create_multiple_events(db_session):

    db, incident = db_session

    create_rule(db, name="High severity rule", severity="HIGH")
    create_rule(db, name="Payment service rule", service="payment-service")
    create_rule(db, name="General rule")

    result = evaluate_alert_rules(db, incident)

    assert result["evaluated_rules"] == 3
    assert result["triggered_count"] == 3
    assert db.query(AlertEvent).count() == 3


def test_duplicate_evaluation_does_not_create_duplicate_event(db_session):

    db, incident = db_session

    create_rule(db)

    first_result = evaluate_alert_rules(db, incident)
    second_result = evaluate_alert_rules(db, incident)

    assert first_result["triggered_count"] == 1
    assert second_result["triggered_count"] == 0
    assert db.query(AlertEvent).count() == 1