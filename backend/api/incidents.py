
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Literal

from backend.database import SessionLocal
from backend.services.anomaly_detection import detect_service_anomalies
from backend.services.incident_service import create_incident
from backend.services.incident_history_service import analyze_incident_history
class IncidentStatusUpdate(BaseModel):

    status: Literal[
        "OPEN",
        "INVESTIGATING",
        "RESOLVED"
    ]

router = APIRouter()


# Database session dependency
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# Detect anomalies and create incidents
@router.post("/incidents/detect-and-create")
def detect_and_create_incidents(
    threshold: float = 2.5,
    db: Session = Depends(get_db)
):

    # Step 1: Run service-level anomaly detection
    analysis = detect_service_anomalies(
        db=db,
        threshold=threshold
    )

    created_incidents = []
    existing_incidents = []

    # Step 2: Process each service
    for service_result in analysis["services"]:

        # Skip services without detected anomalies
        if service_result["status"] != "ANOMALY_DETECTED":
            continue

        # Step 3: Process detected anomalies
        for anomaly in service_result["anomalies"]:

            result = create_incident(
                db=db,
                service=service_result["service"],
                anomaly_type="LOG_VOLUME_SPIKE",
                title=f"Abnormal log volume detected: {service_result['service']}",
                description=(
                    f"Service generated {anomaly['total_logs']} logs "
                    f"at {anomaly['hour']}. "
                    f"Historical average: "
                    f"{service_result['historical_average']} logs. "
                    f"Z-score: {anomaly['z_score']}."
                ),
                observed_value=anomaly["total_logs"],
                baseline_value=service_result["historical_average"],
                z_score=anomaly["z_score"],
                detected_at=anomaly["hour"]
            )

            # Step 4: Separate new and existing incidents
            if result["created"]:
                created_incidents.append(result)
            else:
                existing_incidents.append(result)

    # Step 5: Return final result
    return {
        "message": "Incident detection process completed",
        "total_services_analyzed": analysis["total_services_analyzed"],
        "new_incidents_created": len(created_incidents),
        "existing_incidents_skipped": len(existing_incidents),
        "created_incidents": created_incidents,
        "existing_incidents": existing_incidents
    }


# Retrieve all incidents
@router.get("/incidents")
def get_incidents(db: Session = Depends(get_db)):

    from backend.models.incident_model import Incident

    incidents = (
        db.query(Incident)
        .order_by(Incident.detected_at.desc())
        .all()
    )

    return {
        "total_incidents": len(incidents),
        "incidents": [
            {
                "id": incident.id,
                "title": incident.title,
                "service": incident.service,
                "severity": incident.severity,
                "anomaly_type": incident.anomaly_type,
                "description": incident.description,
                "detected_at": incident.detected_at.isoformat(),
                "status": incident.status,
                "observed_value": incident.observed_value,
                "baseline_value": incident.baseline_value,
                "z_score": incident.z_score
            }
            for incident in incidents
        ]
    }
# Update incident status
@router.patch("/incidents/{incident_id}/status")
def update_incident_status(
    incident_id: int,
    update: IncidentStatusUpdate,
    db: Session = Depends(get_db)
):

    from backend.models.incident_model import Incident

    # Step 1: Find the incident
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    # Step 2: Define allowed transitions
    allowed_transitions = {
        "OPEN": ["INVESTIGATING"],
        "INVESTIGATING": ["RESOLVED"],
        "RESOLVED": ["OPEN"]
    }

    current_status = incident.status
    new_status = update.status

    # Step 3: Validate transition
    if new_status not in allowed_transitions[current_status]:

        raise HTTPException(
            status_code=409,
            detail=(
                f"Cannot change incident status "
                f"from {current_status} to {new_status}"
            )
        )

    # Step 4: Update incident
    incident.status = new_status

    db.commit()
    db.refresh(incident)

    # Step 5: Return updated incident
    return {
        "message": "Incident status updated successfully",
        "incident_id": incident.id,
        "service": incident.service,
        "previous_status": current_status,
        "current_status": incident.status
    }
# Retrieve historical incident analysis
@router.get("/incidents/{incident_id}/history")
def get_incident_history(
    incident_id: int,
    db: Session = Depends(get_db)
):

    result = analyze_incident_history(
        db=db,
        incident_id=incident_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return result