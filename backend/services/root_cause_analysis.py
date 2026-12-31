
from sqlalchemy.orm import Session

from backend.models.incident_model import Incident
from backend.services.service_dependencies import (
    find_impacted_services
)


def rank_root_cause_hypotheses(
    db: Session,
    correlation_group: dict
) -> dict:

    incident_ids = correlation_group.get(
        "incident_ids", []
    )

    if not incident_ids:
        return {
            "status": "NO_CANDIDATES",
            "hypotheses": [],
            "total_hypotheses": 0,
            "root_cause_confirmed": False
        }

    incidents = (
        db.query(Incident)
        .filter(Incident.id.in_(incident_ids))
        .order_by(Incident.detected_at)
        .all()
    )

    incidents_by_service = {}

    for incident in incidents:
        incidents_by_service.setdefault(
            incident.service, []
        ).append(incident)

    services = list(incidents_by_service.keys())
    hypotheses = []

    for candidate_service in services:

        impacts = find_impacted_services(
            candidate_service,
            db=db
        )

        for impact in impacts:

            affected_service = impact["service"]

            if affected_service not in incidents_by_service:
                continue

            candidate_incidents = incidents_by_service[
                candidate_service
            ]

            affected_incidents = incidents_by_service[
                affected_service
            ]

            incident_pairs = [
                (candidate, affected)
                for candidate in candidate_incidents
                for affected in affected_incidents
            ]
            candidate_incident, affected_incident = min(
                incident_pairs,
                key=lambda pair: (
                    abs(
                        (
                            pair[1].detected_at
                            - pair[0].detected_at
                        ).total_seconds()
                    ),
                    0 if pair[1].detected_at >= pair[0].detected_at else 1,
                    pair[0].detected_at,
                    pair[0].id,
                    pair[1].id
                )
            )

            time_difference = (
                affected_incident.detected_at
                - candidate_incident.detected_at
            ).total_seconds() / 60

            absolute_time_difference = abs(time_difference)

            if impact["impact_type"] == "DIRECT":
                dependency_score = 50
            else:
                dependency_score = 40



            if time_difference > 0:
                temporal_score = 30
                temporal_assessment = "SUPPORTING"

            elif time_difference < 0:
                temporal_score = -20
                temporal_assessment = "CONTRADICTING"

            else:
                temporal_score = 0
                temporal_assessment = "SIMULTANEOUS"

            proximity_score = 0

            if temporal_assessment == "SUPPORTING":
                if absolute_time_difference <= 5:
                    proximity_score = 20
                elif absolute_time_difference <= 15:
                    proximity_score = 10



            final_score = max(
                0,
                min(
                    100,
                    dependency_score
                    + temporal_score
                    + proximity_score
                )
            )

            supporting_evidence = [
                "A documented dependency relationship exists."
            ]

            limitations = [
                "Dependency and timestamp evidence do not prove causation.",
                "Dependency relationships are configured in the platform and may be incomplete or outdated."
            ]

            if impact["impact_type"] == "INDIRECT":
                supporting_evidence.append(
                    "The candidate service is connected through "
                    "an indirect dependency path."
                )



            if temporal_assessment == "SUPPORTING":
                supporting_evidence.append(
                    "The candidate incident was detected "
                    "before the affected service incident."
                )

            elif temporal_assessment == "CONTRADICTING":
                limitations.append(
                    "The candidate incident was detected "
                    "after the affected service incident."
                )

            else:
                limitations.append(
                    "Both incidents have identical detection timestamps, "
                    "so their temporal order cannot be established."
                )



            if absolute_time_difference > 15:
                limitations.append(
                    "The incident timestamps are more than "
                    "15 minutes apart."
                )

            hypotheses.append({
                "candidate_service": candidate_service,
                "candidate_incident_id": candidate_incident.id,
                "candidate_incident_type": (
                    candidate_incident.anomaly_type
                ),
                "affected_service": affected_service,
                "affected_incident_id": affected_incident.id,
                "dependency_type": impact["impact_type"],
                "dependency_path": impact["dependency_path"],
                "temporal_assessment": temporal_assessment,
                "time_difference_minutes": round(
                    time_difference, 2
                ),
                "scoring_breakdown": {
                    "dependency_score": dependency_score,
                    "temporal_score": temporal_score,
                    "proximity_score": proximity_score
                },
                "candidate_score": final_score,
                "supporting_evidence": supporting_evidence,
                "limitations": limitations
            })
        hypotheses.sort(
        key=lambda item: (
            -item["candidate_score"],
            item["candidate_service"],
            item["affected_service"],
            item["candidate_incident_id"],
            item["affected_incident_id"]
        )
    )
    for index, hypothesis in enumerate(hypotheses, start=1):
        hypothesis["rank"] = index

    return {
        "status": (
            "HYPOTHESES_RANKED"
            if hypotheses
            else "NO_CANDIDATES"
        ),
        "scoring_method": (
            "WEIGHTED_DEPENDENCY_TEMPORAL_HEURISTIC"
        ),
        "score_is_probability": False,
        "total_hypotheses": len(hypotheses),
        "hypotheses": hypotheses,
        "root_cause_confirmed": False
    }
