
from sqlalchemy import (
    Column,
    Integer,
    String,
    UniqueConstraint,
    CheckConstraint
)

from backend.database import Base


class ServiceDependency(Base):

    __tablename__ = "service_dependencies"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    service = Column(
        String(100),
        nullable=False,
        index=True
    )

    depends_on = Column(
        String(100),
        nullable=False,
        index=True
    )

    __table_args__ = (
        UniqueConstraint(
            "service",
            "depends_on",
            name="uq_service_dependency_pair"
        ),
        CheckConstraint(
            "service != depends_on",
            name="ck_service_not_self_dependent"
        )
    )
