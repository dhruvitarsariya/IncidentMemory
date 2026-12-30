from backend.services.service_dependencies import (
    get_service_dependencies,
    find_dependency_relationships,
    find_impacted_services
)
from backend.services.dependency_analysis import (
    analyze_service_dependencies
)


def test_get_service_dependencies():
    dependencies = get_service_dependencies(
        "correlation-test-payment-service"
    )

    assert dependencies == [
        "correlation-test-inventory-service"
    ]


def test_find_direct_dependency_relationship():
    services = [
        "correlation-test-payment-service",
        "correlation-test-inventory-service",
        "correlation-test-auth-service"
    ]

    relationships = find_dependency_relationships(services)

    assert len(relationships) == 1

    assert relationships[0]["service"] == (
        "correlation-test-payment-service"
    )

    assert relationships[0]["depends_on"] == (
        "correlation-test-inventory-service"
    )


def test_no_dependency_relationship():
    services = [
        "correlation-test-payment-service",
        "correlation-test-auth-service"
    ]

    relationships = find_dependency_relationships(services)

    assert relationships == []


def test_unknown_service_returns_empty_dependencies():
    dependencies = get_service_dependencies(
        "unknown-service"
    )

    assert dependencies == []


def test_dependency_analysis_summary():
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

    result = analyze_service_dependencies(correlation_groups)

    assert result["status"] == "ANALYSIS_COMPLETED"
    assert result["total_groups_analyzed"] == 1
    assert result["groups_with_dependency_evidence"] == 1
    from backend.services.service_dependencies import (
    find_impacted_services
)


def test_direct_service_impact():
    impacted = find_impacted_services(
        "correlation-test-inventory-service"
    )

    assert len(impacted) == 1

    assert impacted[0]["service"] == (
        "correlation-test-payment-service"
    )

    assert impacted[0]["impact_type"] == "DIRECT"


def test_indirect_service_impact():
    impacted = find_impacted_services(
        "correlation-test-database-service"
    )

    assert len(impacted) == 2

    services = [
        item["service"] for item in impacted
    ]

    assert "correlation-test-inventory-service" in services
    assert "correlation-test-payment-service" in services


def test_unknown_service_has_no_impact():
    impacted = find_impacted_services(
        "unknown-service"
    )

    assert impacted == []