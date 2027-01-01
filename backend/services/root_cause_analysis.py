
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
        .order_by(
            Incident.detected_at,
            Incident.id
        )
        .all()
    )

    incidents_by_service = {}

    for incident in incidents:
        incidents_by_service.setdefault(
            incident.service, []
        ).append(incident)

    services = sorted(incidents_by_service.keys())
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

            evidence_counts = {
                "supporting": 0,
                "contradicting": 0,
                "simultaneous": 0
            }

            # Calculate temporal evidence for every incident pair.
            total_proximity_score = 0

            for candidate, affected in incident_pairs:

                pair_time_difference = (
                    affected.detected_at
                    - candidate.detected_at
                ).total_seconds() / 60

                if pair_time_difference > 0:
                    evidence_counts["supporting"] += 1

                    if pair_time_difference <= 5:
                        total_proximity_score += 20

                    elif pair_time_difference <= 15:
                        total_proximity_score += 10

                elif pair_time_difference < 0:
                    evidence_counts["contradicting"] += 1

                else:
                    evidence_counts["simultaneous"] += 1

            # Select a representative pair for display.
            candidate_incident, affected_incident = min(
                incident_pairs,
                key=lambda pair: (
                    abs(
                        (
                            pair[1].detected_at
                            - pair[0].detected_at
                        ).total_seconds()
                    ),
                    0 if (
                        pair[1].detected_at
                        >= pair[0].detected_at
                    ) else 1,
                    pair[0].detected_at,
                    pair[0].id,
                    pair[1].id
                )
            )

            time_difference = (
                affected_incident.detected_at
                - candidate_incident.detected_at
            ).total_seconds() / 60

            absolute_time_difference = abs(
                time_difference
            )

            if impact["impact_type"] == "DIRECT":
                dependency_score = 50
            else:
                dependency_score = 40

            # Aggregate temporal score across all pairs.
            total_pairs = len(incident_pairs)

            temporal_score = round(
                (
                    30 * evidence_counts["supporting"]
                    - 20 * evidence_counts["contradicting"]
                ) / total_pairs,
                2
            )

            # Average proximity score across all pairs.
            proximity_score = round(
                total_proximity_score / total_pairs,
                2
            )

            # Representative pair assessment is for display.
            if time_difference > 0:
                temporal_assessment = "SUPPORTING"

            elif time_difference < 0:
                temporal_assessment = "CONTRADICTING"

            else:
                temporal_assessment = "SIMULTANEOUS"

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
                    "The representative candidate incident was "
                    "detected before the affected service incident."
                )

            elif temporal_assessment == "CONTRADICTING":
                limitations.append(
                    "The representative candidate incident was "
                    "detected after the affected service incident."
                )

            else:
                limitations.append(
                    "The representative incidents have identical "
                    "detection timestamps, so their temporal order "
                    "cannot be established."
                )

            if absolute_time_difference > 15:
                limitations.append(
                    "The representative incident timestamps are "
                    "more than 15 minutes apart."
                )

            supporting_evidence.append(
                f"{evidence_counts['supporting']} of "
                f"{total_pairs} incident pairs have supporting "
                "temporal order."
            )

            if evidence_counts["contradicting"] > 0:
                limitations.append(
                    f"{evidence_counts['contradicting']} incident "
                    "pairs have contradicting temporal order."
                )

            if evidence_counts["simultaneous"] > 0:
                limitations.append(
                    f"{evidence_counts['simultaneous']} incident "
                    "pairs have simultaneous detection timestamps."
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
                "incident_pair_evidence": {
                    "total_pairs": total_pairs,
                    "supporting": evidence_counts["supporting"],
                    "contradicting": evidence_counts["contradicting"],
                    "simultaneous": evidence_counts["simultaneous"]
                },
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
