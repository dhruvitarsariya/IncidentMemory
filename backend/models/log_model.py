
from sqlalchemy import Column, Integer, String, DateTime, UniqueConstraint
from backend.database import Base


class LogEntry(Base):

    __tablename__ = "logs"

    __table_args__ = (
        UniqueConstraint("event_id", name="uq_logs_event_id"),
    )

    id = Column(Integer, primary_key=True, index=True)

    event_id = Column(String(36), nullable=False)

    timestamp = Column(DateTime, nullable=False)

    service = Column(String(100), nullable=False)

    level = Column(String(20), nullable=False)

    message = Column(String(5000), nullable=False)

    source = Column(String(200), default="unknown")
