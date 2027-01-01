
from collections import deque

from sqlalchemy.orm import Session

from backend.models.service_dependency_model import ServiceDependency


def analyze_shared_upstream_dependencies(
    services: list[str],
    db: Session
) -> dict:

    unique_services = sorted(set(services))

    if len(unique_services) < 2:
        return {
            "status": "ANALYSIS_COMPLETED",
            "shared_upstream_count": 0,
            "shared_upstream_dependencies": []
        }

    relationships = db.query(ServiceDependency).all()

    dependency_graph = {}

    for relationship in relationships:
        dependency_graph.setdefault(
            relationship.service, []
        ).append(relationship.depends_on)

    for service in dependency_graph:
        dependency_graph[service].sort()

    upstream_evidence = {}

    for service in unique_services:

        queue = deque([
            (service, [service])
        ])

        visited = {service}

        while queue:

            current_service, path = queue.popleft()

            for dependency in dependency_graph.get(
                current_service, []
            ):

                if dependency in visited:
                    continue

                visited.add(dependency)

                dependency_path = path + [dependency]

                upstream_evidence.setdefault(
                    dependency, {}
                )[service] = dependency_path

                queue.append((
                    dependency,
                    dependency_path
                ))

    shared_dependencies = []

    for dependency, evidence in upstream_evidence.items():

        if len(evidence) < 2:
            continue

        shared_dependencies.append({
            "dependency": dependency,
            "affected_services": sorted(evidence.keys()),
            "affected_service_count": len(evidence),
            "dependency_paths": [
                {
                    "service": service,
                    "path": evidence[service]
                }
                for service in sorted(evidence)
            ]
        })

    shared_dependencies.sort(
        key=lambda item: (
            -item["affected_service_count"],
            item["dependency"]
        )
    )

    return {
        "status": "ANALYSIS_COMPLETED",
        "shared_upstream_count": len(shared_dependencies),
        "shared_upstream_dependencies": shared_dependencies
    }
