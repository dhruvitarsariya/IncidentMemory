
from backend.models.service_dependency_model import ServiceDependency
from backend.services.common_cause_analysis import (
    analyze_shared_upstream_dependencies
)
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
@pytest.fixture
def db_session(tmp_path):

    database_file = tmp_path / "common_cause_test.db"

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

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_identifies_shared_direct_dependency(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="database"
        ),
        ServiceDependency(
            service="payments",
            depends_on="database"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] == 1

    shared = result["shared_upstream_dependencies"][0]

    assert shared["dependency"] == "database"
    assert shared["affected_services"] == [
        "orders",
        "payments"
    ]


def test_identifies_shared_transitive_dependency(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="api"
        ),
        ServiceDependency(
            service="payments",
            depends_on="api"
        ),
        ServiceDependency(
            service="api",
            depends_on="database"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    dependencies = {
        item["dependency"]
        for item in result["shared_upstream_dependencies"]
    }

    assert dependencies == {"api", "database"}


def test_ignores_unshared_dependencies(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="orders_db"
        ),
        ServiceDependency(
            service="payments",
            depends_on="payments_db"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] == 0


def test_handles_single_service(db_session):

    result = analyze_shared_upstream_dependencies(
        ["orders"],
        db_session
    )

    assert result["shared_upstream_count"] == 0


def test_handles_duplicate_services(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="database"
        ),
        ServiceDependency(
            service="payments",
            depends_on="database"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] == 1


def test_handles_circular_dependencies(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="api"
        ),
        ServiceDependency(
            service="api",
            depends_on="orders"
        ),
        ServiceDependency(
            service="payments",
            depends_on="api"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] >= 1

from backend.models.service_dependency_model import ServiceDependency
from backend.services.common_cause_analysis import (
    analyze_shared_upstream_dependencies
)


def test_identifies_shared_direct_dependency(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="database"
        ),
        ServiceDependency(
            service="payments",
            depends_on="database"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] == 1

    shared = result["shared_upstream_dependencies"][0]

    assert shared["dependency"] == "database"
    assert shared["affected_services"] == [
        "orders",
        "payments"
    ]


def test_identifies_shared_transitive_dependency(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="api"
        ),
        ServiceDependency(
            service="payments",
            depends_on="api"
        ),
        ServiceDependency(
            service="api",
            depends_on="database"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    dependencies = {
        item["dependency"]
        for item in result["shared_upstream_dependencies"]
    }

    assert dependencies == {"api", "database"}


def test_ignores_unshared_dependencies(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="orders_db"
        ),
        ServiceDependency(
            service="payments",
            depends_on="payments_db"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] == 0


def test_handles_single_service(db_session):

    result = analyze_shared_upstream_dependencies(
        ["orders"],
        db_session
    )

    assert result["shared_upstream_count"] == 0


def test_handles_duplicate_services(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="database"
        ),
        ServiceDependency(
            service="payments",
            depends_on="database"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] == 1


def test_handles_circular_dependencies(db_session):

    db_session.add_all([
        ServiceDependency(
            service="orders",
            depends_on="api"
        ),
        ServiceDependency(
            service="api",
            depends_on="orders"
        ),
        ServiceDependency(
            service="payments",
            depends_on="api"
        )
    ])
    db_session.commit()

    result = analyze_shared_upstream_dependencies(
        ["orders", "payments"],
        db_session
    )

    assert result["shared_upstream_count"] >= 1
