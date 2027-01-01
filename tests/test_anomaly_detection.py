from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend.models.log_model import LogEntry
from backend.services.anomaly_detection import (
    detect_log_volume_anomalies,
    detect_service_anomalies,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(bind=engine)
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def add_logs(db, service, timestamp, count):
    for _ in range(count):
        db.add(
            LogEntry(
                event_id=str(uuid4()),
                timestamp=timestamp,
                service=service,
                level="INFO",
                message="Test log",
                source="pytest",
            )
        )

    db.commit()


def test_insufficient_data(db):
    add_logs(db, "test-service", datetime(2027, 1, 1, 10), 5)

    result = detect_log_volume_anomalies(db)

    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["total_intervals"] == 1


def test_zero_variation(db):
    start = datetime(2027, 1, 1, 10)

    for hour in range(5):
        add_logs(db, "test-service", start + timedelta(hours=hour), 5)

    result = detect_log_volume_anomalies(db)

    assert result["status"] == "NO_VARIATION"
    assert result["standard_deviation"] == 0
    assert result["anomalies"] == []


def test_normal_log_volume(db):
    start = datetime(2027, 1, 1, 10)

    counts = [10, 12, 11, 13, 12]

    for hour, count in enumerate(counts):
        add_logs(db, "test-service", start + timedelta(hours=hour), count)

    result = detect_log_volume_anomalies(db)

    assert result["status"] == "ANALYSIS_COMPLETED"
    assert result["total_anomalies"] == 0


def test_abnormal_log_volume(db):
    start = datetime(2027, 1, 1, 10)

    counts = [10, 12, 11, 13, 50]

    for hour, count in enumerate(counts):
        add_logs(db, "test-service", start + timedelta(hours=hour), count)

    result = detect_log_volume_anomalies(db)

    assert result["status"] == "ANALYSIS_COMPLETED"
    assert result["total_anomalies"] == 1
    assert result["anomalies"][0]["total_logs"] == 50


def test_service_anomaly_detection(db):
    start = datetime(2027, 1, 1, 10)

    counts = [10, 12, 11, 13, 50]

    for hour, count in enumerate(counts):
        add_logs(db, "payment-service", start + timedelta(hours=hour), count)

    result = detect_service_anomalies(db)

    assert result["total_services_analyzed"] == 1
    assert result["services"][0]["service"] == "payment-service"
    assert result["services"][0]["status"] == "ANOMALY_DETECTED"
    assert len(result["services"][0]["anomalies"]) == 1