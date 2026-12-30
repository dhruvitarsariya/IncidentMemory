from sqlalchemy.orm import Session

from backend.models.service_dependency_model import ServiceDependency


def build_dependency_graph(
    db: Session
) -> dict:
    """
    Build a directed service dependency graph.

    Each service is represented as a node.
    Each dependency is represented as a directed edge.

    Edge direction:
    service -> depends_on
    """

    records = (
        db.query(ServiceDependency)
        .order_by(ServiceDependency.id)
        .all()
    )

    nodes = set()
    edges = []

    for record in records:

        nodes.add(record.service)
        nodes.add(record.depends_on)

        edges.append({
            "source": record.service,
            "target": record.depends_on
        })

    return {
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "nodes": [
            {
                "id": service,
                "label": service
            }
            for service in sorted(nodes)
        ],
        "edges": edges
    }