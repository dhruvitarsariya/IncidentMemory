
import pytest

from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.incident_model import Incident
from backend.models.service_dependency_model import ServiceDependency
from backend.services.root_cause_analysis import (
    rank_root_cause_hypotheses
)


@pytest.fixture
def db_session(tmp_path):

    database_file = tmp_path / "root_cause_test.db"

    engine = create_engine(
        f"sqlite:///{database_file.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    db = TestingSessionLocal()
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
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def add_incident(
    db,
    service,
    anomaly_type,
    timestamp
):

    incident = Incident(
        title=f"Test incident - {service}",
        service=service,
        severity="HIGH",
        anomaly_type=anomaly_type,
        description="Automated root cause test",
        detected_at=datetime.strptime(
            timestamp,
            "%Y-%m-%d %H:%M:%S"
        ),
        status="OPEN"
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return incident


def analyze_pair(db, candidate, affected):

    result = rank_root_cause_hypotheses(
        db=db,
        correlation_group={
            "incident_ids": [
                candidate.id,
                affected.id
            ]
        }
    )

    return result


def test_direct_dependency_supporting_timeline(db_session):

    inventory = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 09:55:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = analyze_pair(
        db_session,
        inventory,
        payment
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["dependency_type"] == "DIRECT"
    assert hypothesis["temporal_assessment"] == "SUPPORTING"
    assert hypothesis["candidate_score"] == 100


def test_direct_dependency_contradicting_timeline(db_session):

    inventory = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 10:05:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = analyze_pair(
        db_session,
        inventory,
        payment
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["temporal_assessment"] == "CONTRADICTING"
    assert hypothesis["candidate_score"] == 30


def test_indirect_dependency_supporting_timeline(db_session):

    database = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2026-12-29 09:55:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = analyze_pair(
        db_session,
        database,
        payment
    )

    matching = [
        item for item in result["hypotheses"]
        if item["affected_service"]
        == "correlation-test-payment-service"
    ]

    assert len(matching) == 1

    hypothesis = matching[0]

    assert hypothesis["dependency_type"] == "INDIRECT"
    assert hypothesis["temporal_assessment"] == "SUPPORTING"
    assert hypothesis["candidate_score"] == 90


def test_incidents_more_than_15_minutes_apart(db_session):

    inventory = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 09:40:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = analyze_pair(
        db_session,
        inventory,
        payment
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["time_difference_minutes"] == 20
    assert hypothesis["temporal_assessment"] == "SUPPORTING"
    assert hypothesis["scoring_breakdown"]["proximity_score"] == 0
    assert hypothesis["candidate_score"] == 80


def test_multiple_incidents_select_closest_pair(db_session):

    inventory_first = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 09:50:00"
    )

    inventory_second = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_FAILURE",
        "2026-12-29 10:05:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                inventory_first.id,
                inventory_second.id,
                payment.id
            ]
        }
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["candidate_incident_id"] == inventory_second.id
    assert hypothesis["affected_incident_id"] == payment.id
    assert hypothesis["time_difference_minutes"] == -5
    assert hypothesis["scoring_breakdown"]["temporal_score"] == 5
    assert hypothesis["scoring_breakdown"]["proximity_score"] == 5
    assert hypothesis["candidate_score"] == 60

def test_simultaneous_incidents_do_not_support_causation(db_session):

    inventory = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 10:00:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = analyze_pair(
        db_session,
        inventory,
        payment
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["temporal_assessment"] == "SIMULTANEOUS"
    assert hypothesis["scoring_breakdown"]["temporal_score"] == 0
    assert hypothesis["scoring_breakdown"]["proximity_score"] == 0
    assert hypothesis["candidate_score"] == 50

def test_equal_distance_candidates_use_earlier_incident(db_session):

    inventory_earlier = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 09:55:00"
    )

    inventory_later = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_FAILURE",
        "2026-12-29 10:05:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                inventory_later.id,
                payment.id,
                inventory_earlier.id
            ]
        }
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["candidate_incident_id"] == inventory_earlier.id
    assert hypothesis["affected_incident_id"] == payment.id
    assert hypothesis["time_difference_minutes"] == 5


def test_equal_timestamp_candidates_use_lower_incident_id(db_session):

    inventory_first = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 10:00:00"
    )

    inventory_second = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_FAILURE",
        "2026-12-29 10:00:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    assert inventory_first.id < inventory_second.id

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                inventory_second.id,
                payment.id,
                inventory_first.id
            ]
        }
    )

    hypothesis = result["hypotheses"][0]

    assert hypothesis["candidate_incident_id"] == inventory_first.id
    assert hypothesis["affected_incident_id"] == payment.id
    assert hypothesis["time_difference_minutes"] == 0


def test_equal_score_hypotheses_have_deterministic_order(db_session):
    database = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2026-12-29 09:55:00"
    )

    inventory = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "DATABASE_TIMEOUT",
        "2026-12-29 09:50:00"
    )

    payment = add_incident(
        db_session,
        "correlation-test-payment-service",
        "PAYMENT_FAILURE",
        "2026-12-29 10:00:00"
    )

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                database.id,
                inventory.id,
                payment.id
            ]
        }
    )

    hypotheses = result["hypotheses"]

    equal_score_hypotheses = [
        hypothesis
        for hypothesis in hypotheses
        if hypothesis["affected_service"]
        == "correlation-test-payment-service"
    ]

    assert len(equal_score_hypotheses) == 2

    assert (
        equal_score_hypotheses[0]["candidate_score"]
        == equal_score_hypotheses[1]["candidate_score"]
    )

    assert [
        hypothesis["candidate_service"]
        for hypothesis in equal_score_hypotheses
    ] == [
        "correlation-test-database-service",
        "correlation-test-inventory-service"
    ]

    assert [
        hypothesis["rank"]
        for hypothesis in equal_score_hypotheses
    ] == sorted(
        hypothesis["rank"]
        for hypothesis in equal_score_hypotheses
    )

def test_multiple_incident_pairs_aggregate_temporal_evidence(
    db_session
):
    candidate1 = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2027-01-01 10:00:00"
    )
    candidate2 = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2027-01-01 10:10:00"
    )
    affected1 = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "SERVICE_FAILURE",
        "2027-01-01 10:05:00"
    )
    affected2 = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "SERVICE_FAILURE",
        "2027-01-01 10:15:00"
    )

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                candidate1.id,
                candidate2.id,
                affected1.id,
                affected2.id
            ]
        }
    )

    hypothesis = next(
        item for item in result["hypotheses"]
        if item["candidate_service"]
        == "correlation-test-database-service"
        and item["affected_service"]
        == "correlation-test-inventory-service"
    )

    assert hypothesis["incident_pair_evidence"] == {
        "total_pairs": 4,
        "supporting": 3,
        "contradicting": 1,
        "simultaneous": 0
    }


def test_simultaneous_incident_pairs_are_counted(
    db_session
):
    candidate1 = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2027-01-01 10:00:00"
    )
    candidate2 = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2027-01-01 10:10:00"
    )
    affected1 = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "SERVICE_FAILURE",
        "2027-01-01 10:00:00"
    )
    affected2 = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "SERVICE_FAILURE",
        "2027-01-01 10:15:00"
    )

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                candidate1.id,
                candidate2.id,
                affected1.id,
                affected2.id
            ]
        }
    )

    hypothesis = next(
        item for item in result["hypotheses"]
        if item["candidate_service"]
        == "correlation-test-database-service"
        and item["affected_service"]
        == "correlation-test-inventory-service"
    )

    assert hypothesis["incident_pair_evidence"] == {
        "total_pairs": 4,
        "supporting": 2,
        "contradicting": 1,
        "simultaneous": 1
    }


def test_aggregate_temporal_evidence_affects_candidate_score(
    db_session
):
    candidate1 = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2027-01-01 10:00:00"
    )
    candidate2 = add_incident(
        db_session,
        "correlation-test-database-service",
        "DATABASE_FAILURE",
        "2027-01-01 10:10:00"
    )
    affected1 = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "SERVICE_FAILURE",
        "2027-01-01 10:05:00"
    )
    affected2 = add_incident(
        db_session,
        "correlation-test-inventory-service",
        "SERVICE_FAILURE",
        "2027-01-01 10:15:00"
    )

    result = rank_root_cause_hypotheses(
        db=db_session,
        correlation_group={
            "incident_ids": [
                candidate1.id,
                candidate2.id,
                affected1.id,
                affected2.id
            ]
        }
    )

    hypothesis = next(
        item for item in result["hypotheses"]
        if item["candidate_service"]
        == "correlation-test-database-service"
        and item["affected_service"]
        == "correlation-test-inventory-service"
    )

    assert hypothesis["scoring_breakdown"]["temporal_score"] == 17.5
    assert hypothesis["scoring_breakdown"]["proximity_score"] == 12.5
    assert hypothesis["candidate_score"] == 80
