
from contextlib import contextmanager

from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models.service_dependency_model import ServiceDependency


@contextmanager
def _database_session(db: Session = None):
    """
    Use the supplied database session.
    Create a temporary session only for legacy callers
    that do not supply one.
    """
    if db is not None:
        yield db
        return

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def get_service_dependencies(
    service: str,
    db: Session = None
) -> list[str]:

    with _database_session(db) as session:
        records = (
            session.query(ServiceDependency)
            .filter(ServiceDependency.service == service)
            .order_by(ServiceDependency.id)
            .all()
        )

        return [
            record.depends_on
            for record in records
        ]


def find_dependency_relationships(
    services: list[str],
    db: Session = None
) -> list[dict]:

    service_set = set(services)

    if not service_set:
        return []

    with _database_session(db) as session:
        records = (
            session.query(ServiceDependency)
            .filter(
                ServiceDependency.service.in_(service_set),
                ServiceDependency.depends_on.in_(service_set)
            )
            .order_by(ServiceDependency.id)
            .all()
        )

        return [
            {
                "service": record.service,
                "depends_on": record.depends_on,
                "relationship": "DIRECT_DEPENDENCY"
            }
            for record in records
        ]


def find_impacted_services(
    failed_service: str,
    db: Session = None
) -> list[dict]:
    """
    Find services that may be affected when
    the supplied service fails.

    Supports direct and indirect dependencies.
    Reads relationships from the database.
    """

    with _database_session(db) as session:

        records = (
            session.query(ServiceDependency)
            .order_by(ServiceDependency.id)
            .all()
        )

        # Build reverse dependency graph.
        # If A depends on B, failure of B may affect A.
        dependents = {}

        for record in records:
            dependents.setdefault(
                record.depends_on, []
            ).append(record.service)

        impacted = []
        visited = {failed_service}

        queue = [
            (failed_service, [failed_service])
        ]

        while queue:
            current_service, current_path = queue.pop(0)

            for service in dependents.get(
                current_service, []
            ):

                if service in visited:
                    continue

                visited.add(service)

                path = current_path + [service]

                impacted.append({
                    "service": service,
                    "impact_type": (
                        "DIRECT"
                        if len(path) == 2
                        else "INDIRECT"
                    ),
                    "dependency_path": path
                })

                queue.append((service, path))

        return impacted

def find_circular_dependencies(
    db: Session = None
) -> list[list[str]]:
    """
    Detect circular dependencies using Tarjan's
    Strongly Connected Components algorithm.

    Returns groups of services that form dependency cycles.
    """

    with _database_session(db) as session:

        records = (
            session.query(ServiceDependency)
            .order_by(ServiceDependency.id)
            .all()
        )

        graph = {}

        for record in records:
            graph.setdefault(record.service, []).append(
                record.depends_on
            )

            graph.setdefault(record.depends_on, [])

        index = 0
        stack = []
        on_stack = set()

        indices = {}
        low_links = {}

        circular_groups = []

        def strong_connect(node):

            nonlocal index

            indices[node] = index
            low_links[node] = index

            index += 1

            stack.append(node)
            on_stack.add(node)

            for neighbor in graph[node]:

                if neighbor not in indices:

                    strong_connect(neighbor)

                    low_links[node] = min(
                        low_links[node],
                        low_links[neighbor]
                    )

                elif neighbor in on_stack:

                    low_links[node] = min(
                        low_links[node],
                        indices[neighbor]
                    )

            if low_links[node] == indices[node]:

                component = []

                while True:

                    member = stack.pop()
                    on_stack.remove(member)

                    component.append(member)

                    if member == node:
                        break

                if len(component) > 1:
                    circular_groups.append(
                        sorted(component)
                    )

                elif node in graph[node]:
                    circular_groups.append([node])

        for node in sorted(graph):

            if node not in indices:
                strong_connect(node)

        return sorted(
            circular_groups,
            key=lambda group: group[0]
        )
