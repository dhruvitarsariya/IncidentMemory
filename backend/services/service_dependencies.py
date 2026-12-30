# backend/services/service_dependencies.py

# Each key is a service.
# Each value contains the services it directly depends on.

SERVICE_DEPENDENCIES = {
    "correlation-test-payment-service": [
        "correlation-test-inventory-service"
    ],

    "correlation-test-inventory-service": [
        "correlation-test-database-service"
    ],

    "correlation-test-auth-service": [
        "correlation-test-identity-provider"
    ],

    "correlation-test-notification-service": [
        "correlation-test-message-broker"
    ]
}


def get_service_dependencies(service: str) -> list[str]:
    """
    Return the direct dependencies of a service.
    """
    return SERVICE_DEPENDENCIES.get(service, [])


def find_dependency_relationships(services: list[str]) -> list[dict]:
    """
    Find direct dependency relationships between services
    present in the supplied incident group.
    """

    service_set = set(services)
    relationships = []

    for service in services:
        dependencies = get_service_dependencies(service)

        for dependency in dependencies:
            if dependency in service_set:
                relationships.append({
                    "service": service,
                    "depends_on": dependency,
                    "relationship": "DIRECT_DEPENDENCY"
                })

    return relationships
def find_impacted_services(failed_service: str) -> list[dict]:
    """
    Find all services that may be affected when
    the supplied service fails.

    Supports direct and indirect dependencies.
    """

    impacted = []
    visited = {failed_service}
    queue = [(failed_service, [failed_service])]

    while queue:
        current_service, current_path = queue.pop(0)

        # Find services that directly depend on
        # the current service.
        for service, dependencies in SERVICE_DEPENDENCIES.items():

            if current_service in dependencies and service not in visited:

                visited.add(service)

                path = current_path + [service]

                impacted.append({
                    "service": service,
                    "impact_type": (
                        "DIRECT" if len(path) == 2
                        else "INDIRECT"
                    ),
                    "dependency_path": path
                })

                queue.append((service, path))

    return impacted