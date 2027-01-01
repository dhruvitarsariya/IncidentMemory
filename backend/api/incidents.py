
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Literal

from backend.database import SessionLocal
from backend.models.incident_model import Incident
from backend.services.anomaly_detection import detect_service_anomalies
from backend.services.incident_service import create_incident
from backend.services.alerting_service import evaluate_alert_rules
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
    analysis = detect_service_anomalies(
        db=db,
        threshold=threshold
    )

    created_incidents = []
    existing_incidents = []

    for service_result in analysis["services"]:

        if service_result["status"] != "ANOMALY_DETECTED":
            continue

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

            if result["created"]:

                incident = db.query(Incident).filter(
                    Incident.id == result["incident_id"]
                ).first()

                if incident is None:
                    raise HTTPException(
                        status_code=500,
                        detail="Created incident could not be retrieved"
                    )

                alert_result = evaluate_alert_rules(
                    db=db,
                    incident=incident
                )

                result["alert_evaluation"] = alert_result

                created_incidents.append(result)

            else:
                existing_incidents.append(result)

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
                "acknowledged_at": (
                    incident.acknowledged_at.isoformat()
                    if incident.acknowledged_at else None
                ),
                "resolved_at": (
                    incident.resolved_at.isoformat()
                    if incident.resolved_at else None
                ),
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

    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    allowed_transitions = {
        "OPEN": "INVESTIGATING",
        "INVESTIGATING": "RESOLVED",
        "RESOLVED": "OPEN"
    }

    previous_status = incident.status

    if allowed_transitions.get(previous_status) != update.status:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Invalid status transition: "
                f"{previous_status} to {update.status}"
            )
        )

    now = datetime.now(timezone.utc)

    if previous_status == "OPEN" and update.status == "INVESTIGATING":
        incident.acknowledged_at = now

    elif previous_status == "INVESTIGATING" and update.status == "RESOLVED":
        incident.resolved_at = now

    elif previous_status == "RESOLVED" and update.status == "OPEN":
        incident.acknowledged_at = None
        incident.resolved_at = None

    incident.status = update.status

    db.commit()
    db.refresh(incident)

    return {
        "message": "Incident status updated successfully",
        "incident_id": incident.id,
        "previous_status": previous_status,
        "current_status": incident.status,
        "acknowledged_at": (
            incident.acknowledged_at.isoformat()
            if incident.acknowledged_at else None
        ),
        "resolved_at": (
            incident.resolved_at.isoformat()
            if incident.resolved_at else None
        )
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
