
from datetime import datetime

from sqlalchemy.orm import Session

from backend.models.incident_model import Incident


def create_incident(
    db: Session,
    service: str,
    anomaly_type: str,
    title: str,
    description: str,
    observed_value: float,
    baseline_value: float,
    z_score: float,
    detected_at: str
):
    # Step 1: Convert the detected anomaly hour into datetime
    event_time = datetime.strptime(
        detected_at,
        "%Y-%m-%d %H:%M:%S"
    )

    # Step 2: Check whether this incident already exists
    existing_incident = db.query(Incident).filter(
        Incident.service == service,
        Incident.anomaly_type == anomaly_type,
        Incident.detected_at == event_time
    ).first()

    # Step 3: Prevent duplicate incident creation
    if existing_incident:

        return {
            "message": "Incident already exists",
            "created": False,
            "incident_id": existing_incident.id
        }

    # Step 4: Assign a demonstration severity
    severity = "HIGH" if z_score >= 5 else "MEDIUM"

    # Step 5: Create the incident record
    new_incident = Incident(
        title=title,
        service=service,
        severity=severity,
        anomaly_type=anomaly_type,
        description=description,
        detected_at=event_time,
        status="OPEN",
        observed_value=observed_value,
        baseline_value=baseline_value,
        z_score=z_score
    )

    # Step 6: Save incident in the database
    try:
        db.add(new_incident)
        db.commit()
        db.refresh(new_incident)

    except Exception:
        db.rollback()
        raise

    # Step 7: Return the saved incident details
    return {
        "message": "Incident created successfully",
        "created": True,
        "incident_id": new_incident.id,
        "service": new_incident.service,
        "severity": new_incident.severity,
        "status": new_incident.status,
        "anomaly_type": new_incident.anomaly_type,
        "detected_at": new_incident.detected_at.isoformat()
    }
    