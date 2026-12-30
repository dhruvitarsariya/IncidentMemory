from sqlalchemy.orm import Session

from backend.services.incident_correlation import (
    correlate_incidents
)

from backend.services.dependency_analysis import (
    analyze_service_dependencies
)

from backend.services.service_dependencies import (
    find_impacted_services
)

from backend.services.root_cause_analysis import (
    rank_root_cause_hypotheses
)


def investigate_incidents(
    db: Session,
    time_window_minutes: int = 15
):

    # Step 1: Temporal correlation
    temporal_result = correlate_incidents(
        db=db,
        time_window_minutes=time_window_minutes
    )

    groups = temporal_result.get(
        "correlation_groups", []
    )

    # Step 2: Dependency analysis
    dependency_result = analyze_service_dependencies(
        groups
    )

    investigation_groups = []
    all_hypotheses = []

    for index, group in enumerate(groups):

        services = group.get("services", [])

        # Reuse the dependency analysis already completed.
        dependency_evidence = (
            dependency_result["dependency_analysis"][index]
            ["dependency_relationships"]
        )

        # Step 3: Impact analysis
        impacted_services = []

        for service in services:

            impacts = find_impacted_services(service)

            for impact in impacts:

                if impact["service"] not in services:

                    if not any(
                        existing["service"] == impact["service"]
                        for existing in impacted_services
                    ):
                        impacted_services.append(impact)

        # Step 4: Root-cause hypothesis ranking
        root_cause_result = rank_root_cause_hypotheses(
            db=db,
            correlation_group=group
        )

        hypotheses = root_cause_result["hypotheses"]

        all_hypotheses.extend(hypotheses)

        investigation_groups.append({
            "incident_ids": group.get("incident_ids", []),
            "services": services,

            "temporal_correlation_score": (
                group.get("temporal_correlation_score")
            ),

            "dependency_evidence": dependency_evidence,

            "potential_impacted_services": impacted_services,

            "root_cause_hypotheses": hypotheses
        })

    return {
        "status": "INVESTIGATION_COMPLETED",

        "total_incidents_analyzed": (
            temporal_result["total_incidents_analyzed"]
        ),

        "correlation_groups_found": len(groups),

        "groups_with_dependency_evidence": (
            dependency_result[
                "groups_with_dependency_evidence"
            ]
        ),

        "total_root_cause_hypotheses": len(all_hypotheses),

        "root_cause_hypotheses": all_hypotheses,

        "investigation_groups": investigation_groups,

        "root_cause_confirmed": False
    }