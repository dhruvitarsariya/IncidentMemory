from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal
from uuid import UUID


class LogRecord(BaseModel):

    event_id: UUID

    timestamp: datetime

    service: str = Field(min_length=1, max_length=100)

    level: Literal[
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    ]

    message: str = Field(min_length=1, max_length=5000)

    source: str = Field(
        default="unknown",
        max_length=200
    )