from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


Severity = Literal["HIGH", "MEDIUM"]


class AlertRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    severity: Severity | None = None
    service: str | None = Field(default=None, max_length=100)
    anomaly_type: str | None = Field(default=None, max_length=100)
    enabled: bool = True


class AlertRuleUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    severity: Severity | None = None
    service: str | None = Field(default=None, max_length=100)
    anomaly_type: str | None = Field(default=None, max_length=100)
    enabled: bool


class AlertRuleResponse(BaseModel):
    id: int
    name: str
    severity: Severity | None
    service: str | None
    anomaly_type: str | None
    enabled: bool

    model_config = ConfigDict(from_attributes=True)