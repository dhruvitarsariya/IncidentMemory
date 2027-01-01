
from sqlalchemy import Column, Integer, String, DateTime, Float, Text
from datetime import datetime, timezone

from backend.database import Base


class Incident(Base):

    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    service = Column(String(100), nullable=False, index=True)

    severity = Column(String(20), nullable=False)

    anomaly_type = Column(String(100), nullable=False)

    description = Column(Text, nullable=False)

    detected_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    status = Column(
        String(30),
        default="OPEN",
        nullable=False
    )

    acknowledged_at = Column(
        DateTime,
        nullable=True
    )

    resolved_at = Column(
        DateTime,
        nullable=True
    )

    observed_value = Column(Float, nullable=True)

    baseline_value = Column(Float, nullable=True)

    z_score = Column(Float, nullable=True)
