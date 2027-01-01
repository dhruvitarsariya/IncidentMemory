from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint
)
from datetime import datetime, timezone

from backend.database import Base


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, unique=True)
    severity = Column(String(20), nullable=True)
    service = Column(String(100), nullable=True)
    anomaly_type = Column(String(100), nullable=True)
    enabled = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id = Column(Integer, primary_key=True, index=True)

    rule_id = Column(
        Integer,
        ForeignKey("alert_rules.id", ondelete="RESTRICT"),
        nullable=False
    )

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id", ondelete="RESTRICT"),
        nullable=False
    )

    triggered_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    processing_status = Column(
        String(30),
        default="PENDING",
        nullable=False
    )
    processed_at = Column(
        DateTime,
        nullable=True
    )

    failure_reason = Column(
        String(500),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "rule_id",
            "incident_id",
            name="uq_alert_event_rule_incident"
        ),
    )
