
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.service_dependency_model import ServiceDependency

from backend.services.service_dependencies import (
    get_service_dependencies,
    find_dependency_relationships,
    find_impacted_services
)

from backend.services.dependency_analysis import (
    analyze_service_dependencies
)
from backend.services.service_dependencies import (
    find_circular_dependencies
)
from backend.services.dependency_graph import (
    build_dependency_graph
)

@pytest.fixture
def db_session(tmp_path):

    database_file = tmp_path / "service_dependencies_test.db"

    test_engine = create_engine(
        f"sqlite:///{database_file.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    db = TestingSessionLocal()

    try:
        db.add_all([
            ServiceDependency(
                service="correlation-test-payment-service",
                depends_on="correlation-test-inventory-service"
            ),
            ServiceDependency(
                service="correlation-test-inventory-service",
                depends_on="correlation-test-database-service"
            ),
            ServiceDependency(
                service="correlation-test-auth-service",
                depends_on="correlation-test-identity-provider"
            ),
            ServiceDependency(
                service="correlation-test-notification-service",
                depends_on="correlation-test-message-broker"
            )
        ])

        db.commit()

        yield db

    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def test_get_service_dependencies(db_session):

    dependencies = get_service_dependencies(
        "correlation-test-payment-service",
        db=db_session
    )

    assert dependencies == [
        "correlation-test-inventory-service"
    ]


def test_find_direct_dependency_relationship(db_session):

    services = [
        "correlation-test-payment-service",
        "correlation-test-inventory-service",
        "correlation-test-auth-service"
    ]

    relationships = find_dependency_relationships(
        services,
        db=db_session
    )

    assert len(relationships) == 1

    assert relationships[0]["service"] == (
        "correlation-test-payment-service"
    )

    assert relationships[0]["depends_on"] == (
        "correlation-test-inventory-service"
    )


def test_no_dependency_relationship(db_session):

    services = [
        "correlation-test-payment-service",
        "correlation-test-auth-service"
    ]

    relationships = find_dependency_relationships(
        services,
        db=db_session
    )

    assert relationships == []


def test_unknown_service_returns_empty_dependencies(db_session):

    dependencies = get_service_dependencies(
        "unknown-service",
        db=db_session
    )

    assert dependencies == []


def test_dependency_analysis_summary(db_session):

    correlation_groups = [
        {
            "incident_ids": [2, 3, 4],
            "services": [
                "correlation-test-payment-service",
                "correlation-test-inventory-service",
                "correlation-test-auth-service"
            ]
        }
    ]

    result = analyze_service_dependencies(
        correlation_groups,
        db=db_session
    )

    assert result["status"] == "ANALYSIS_COMPLETED"
    assert result["total_groups_analyzed"] == 1
    assert result["groups_with_dependency_evidence"] == 1


def test_direct_service_impact(db_session):

    impacted = find_impacted_services(
        "correlation-test-inventory-service",
        db=db_session
    )

    assert len(impacted) == 1

    assert impacted[0]["service"] == (
        "correlation-test-payment-service"
    )

    assert impacted[0]["impact_type"] == "DIRECT"


def test_indirect_service_impact(db_session):

    impacted = find_impacted_services(
        "correlation-test-database-service",
        db=db_session
    )

    assert len(impacted) == 2

    services = [
        item["service"] for item in impacted
    ]

    assert "correlation-test-inventory-service" in services
    assert "correlation-test-payment-service" in services


def test_unknown_service_has_no_impact(db_session):

    impacted = find_impacted_services(
        "unknown-service",
        db=db_session
    )

    assert impacted == []

def test_detect_circular_dependency(db_session):

    db_session.add_all([
        ServiceDependency(
            service="cycle-service-a",
            depends_on="cycle-service-b"
        ),
        ServiceDependency(
            service="cycle-service-b",
            depends_on="cycle-service-c"
        ),
        ServiceDependency(
            service="cycle-service-c",
            depends_on="cycle-service-a"
        )
    ])

    db_session.commit()

    cycles = find_circular_dependencies(
        db=db_session
    )

    assert cycles == [[
        "cycle-service-a",
        "cycle-service-b",
        "cycle-service-c"
    ]]


def test_no_circular_dependency(db_session):

    cycles = find_circular_dependencies(
        db=db_session
    )

    assert cycles == []


def test_detect_multiple_circular_dependencies(db_session):

    db_session.add_all([
        ServiceDependency(
            service="cycle-a",
            depends_on="cycle-b"
        ),
        ServiceDependency(
            service="cycle-b",
            depends_on="cycle-a"
        ),
        ServiceDependency(
            service="cycle-x",
            depends_on="cycle-y"
        ),
        ServiceDependency(
            service="cycle-y",
            depends_on="cycle-z"
        ),
        ServiceDependency(
            service="cycle-z",
            depends_on="cycle-x"
        )
    ])

    db_session.commit()

    cycles = find_circular_dependencies(
        db=db_session
    )

    assert cycles == [
        ["cycle-a", "cycle-b"],
        ["cycle-x", "cycle-y", "cycle-z"]
    ]
def test_build_dependency_graph(db_session):

    graph = build_dependency_graph(
        db=db_session
    )

    assert graph["total_nodes"] == 7
    assert graph["total_edges"] == 4

    assert {
        "id": "correlation-test-payment-service",
        "label": "correlation-test-payment-service"
    } in graph["nodes"]

    assert {
        "source": "correlation-test-payment-service",
        "target": "correlation-test-inventory-service"
    } in graph["edges"]


def test_empty_dependency_graph(db_session):

    db_session.query(ServiceDependency).delete()
    db_session.commit()

    graph = build_dependency_graph(
        db=db_session
    )

    assert graph["total_nodes"] == 0
    assert graph["total_edges"] == 0
    assert graph["nodes"] == []
    assert graph["edges"] == []


def test_dependency_graph_contains_all_services(db_session):

    graph = build_dependency_graph(
        db=db_session
    )

    node_ids = {
        node["id"]
        for node in graph["nodes"]
    }

    assert "correlation-test-payment-service" in node_ids
    assert "correlation-test-inventory-service" in node_ids
    assert "correlation-test-database-service" in node_ids
    assert "correlation-test-auth-service" in node_ids
    assert "correlation-test-identity-provider" in node_ids
    assert "correlation-test-notification-service" in node_ids
    assert "correlation-test-message-broker" in node_ids