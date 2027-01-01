
from statistics import mean

from sqlalchemy.orm import Session

from backend.models.incident_model import Incident


def analyze_incident_history(
    db: Session,
    incident_id: int
):
    # Step 1: Find the incident being investigated
    current_incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
    )

    if current_incident is None:
        return None

    # Step 2: Find earlier incidents with the same
    # service and anomaly type
    historical_incidents = (
        db.query(Incident)
        .filter(
            Incident.service == current_incident.service,
            Incident.anomaly_type == current_incident.anomaly_type,
            Incident.detected_at < current_incident.detected_at
        )
        .order_by(Incident.detected_at.asc(), Incident.id.asc())
        .all()
    )

    # Step 3: Count historical incident statuses
    status_summary = {
        "OPEN": 0,
        "INVESTIGATING": 0,
        "RESOLVED": 0
    }

    for incident in historical_incidents:
        if incident.status in status_summary:
            status_summary[incident.status] += 1

    # Step 4: Calculate intervals between consecutive
    # historical matching incidents
    recurrence_intervals = []

    for index in range(1, len(historical_incidents)):
        previous_time = historical_incidents[index - 1].detected_at
        current_time = historical_incidents[index].detected_at

        interval_minutes = (
            current_time - previous_time
        ).total_seconds() / 60

        recurrence_intervals.append(interval_minutes)

    average_interval = (
        mean(recurrence_intervals)
        if recurrence_intervals
        else None
    )

    # Step 5: Return historical analysis
    return {
        "incident_id": current_incident.id,
        "service": current_incident.service,
        "anomaly_type": current_incident.anomaly_type,
        "historical_match_count": len(historical_incidents),
        "average_recurrence_interval_minutes": average_interval,
        "historical_status_summary": status_summary,
        "historical_incidents": [
            {
                "id": incident.id,
                "title": incident.title,
                "severity": incident.severity,
                "status": incident.status,
                "detected_at": incident.detected_at.isoformat()
            }
            for incident in historical_incidents
        ],
        "causation_confirmed": False
    }
