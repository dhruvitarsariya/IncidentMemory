
from sqlalchemy.orm import Session

from backend.services.service_dependencies import (
    find_dependency_relationships
)


def analyze_service_dependencies(
    correlation_groups: list[dict],
    db: Session = None
) -> dict:

    analyzed_groups = []

    for group in correlation_groups:

        services = group.get("services", [])

        relationships = find_dependency_relationships(
            services=services,
            db=db
        )

        analyzed_groups.append({
            "incident_ids": group.get("incident_ids", []),
            "services": services,
            "dependency_relationships_found": len(relationships),
            "dependency_relationships": relationships,
            "dependency_evidence_found": len(relationships) > 0
        })

    return {
        "status": "ANALYSIS_COMPLETED",
        "total_groups_analyzed": len(analyzed_groups),
        "groups_with_dependency_evidence": sum(
            1 for group in analyzed_groups
            if group["dependency_evidence_found"]
        ),
        "dependency_analysis": analyzed_groups
    }
