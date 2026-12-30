
from pydantic import BaseModel, Field, ConfigDict


class ServiceDependencyCreate(BaseModel):
    service: str = Field(min_length=1, max_length=100)
    depends_on: str = Field(min_length=1, max_length=100)


class ServiceDependencyUpdate(BaseModel):
    service: str = Field(min_length=1, max_length=100)
    depends_on: str = Field(min_length=1, max_length=100)


class ServiceDependencyResponse(BaseModel):
    id: int
    service: str
    depends_on: str

    model_config = ConfigDict(from_attributes=True)
