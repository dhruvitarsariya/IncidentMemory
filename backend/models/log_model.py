
from sqlalchemy import Column, Integer, String, DateTime
from backend.database import Base


class LogEntry(Base):

    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)

    timestamp = Column(DateTime, nullable=False)

    service = Column(String(100), nullable=False)

    level = Column(String(20), nullable=False)

    message = Column(String(5000), nullable=False)

    source = Column(String(200), default="unknown")
