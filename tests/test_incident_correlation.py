
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend.models.incident_model import Incident
from backend.services.incident_correlation import correlate_incidents


@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def add_incident(db, service, minutes):

    db.add(
        Incident(
            title=f"{service} incident",
            service=service,
            severity="HIGH",
            anomaly_type="TEST_ANOMALY",
            description="Correlation test incident",
            detected_at=(
                datetime(2027, 1, 1, 10, 0)
                + timedelta(minutes=minutes)
            ),
            status="OPEN",
            observed_value=20,
            baseline_value=5,
            z_score=4.0
        )
    )

    db.commit()


def test_no_incidents(db_session):

    result = correlate_incidents(db_session)

    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["total_incidents_analyzed"] == 0
    assert result["correlation_groups"] == []


def test_single_incident(db_session):

    add_incident(
        db_session,
        "service-a",
        0
    )

    result = correlate_incidents(db_session)

    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["total_incidents_analyzed"] == 1
    assert result["correlation_groups_found"] == 0


def test_incidents_within_time_window_are_grouped(db_session):

    add_incident(db_session, "service-a", 0)
    add_incident(db_session, "service-b", 5)
    add_incident(db_session, "service-c", 10)

    result = correlate_incidents(db_session, 15)

    assert result["correlation_groups_found"] == 1

    group = result["correlation_groups"][0]

    assert group["total_incidents"] == 3
    assert group["time_span_minutes"] == 10
    assert group["correlation_basis"] == "TEMPORAL_PROXIMITY_ONLY"


def test_incidents_outside_time_window_form_separate_groups(db_session):

    add_incident(db_session, "service-a", 0)
    add_incident(db_session, "service-b", 5)
    add_incident(db_session, "service-c", 30)
    add_incident(db_session, "service-d", 35)

    result = correlate_incidents(db_session, 15)

    assert result["correlation_groups_found"] == 2

    assert result["correlation_groups"][0]["total_incidents"] == 2
    assert result["correlation_groups"][1]["total_incidents"] == 2


def test_incident_at_exact_window_boundary_is_grouped(db_session):

    add_incident(db_session, "service-a", 0)
    add_incident(db_session, "service-b", 15)

    result = correlate_incidents(db_session, 15)

    assert result["correlation_groups_found"] == 1
    assert result["correlation_groups"][0]["time_span_minutes"] == 15


def test_non_positive_time_window_is_rejected(db_session):

    with pytest.raises(ValueError):
        correlate_incidents(db_session, 0)

    with pytest.raises(ValueError):
        correlate_incidents(db_session, -5)


def test_correlation_score_is_calculated(db_session):

    add_incident(db_session, "service-a", 0)
    add_incident(db_session, "service-b", 5)

    result = correlate_incidents(db_session, 15)

    group = result["correlation_groups"][0]

    assert group["temporal_correlation_score"] == 0.667
    assert group["root_cause_confirmed"] is False
