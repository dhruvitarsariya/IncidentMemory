
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.models.alert_model import AlertRule, AlertEvent
from backend.models.incident_model import Incident


def evaluate_alert_rules(db: Session, incident: Incident) -> dict:
    """
    Evaluate enabled alert rules against a newly created incident.
    Create one alert event for each matching rule.
    """

    rules = db.query(AlertRule).filter(
        AlertRule.enabled.is_(True)
    ).all()

    triggered_events = []

    for rule in rules:

        # Optional filters: None means match any value.
        if rule.severity is not None:
            if rule.severity != incident.severity:
                continue

        if rule.service is not None:
            if rule.service != incident.service:
                continue

        if rule.anomaly_type is not None:
            if rule.anomaly_type != incident.anomaly_type:
                continue

        # Check whether this rule has already triggered
        # for this incident.
        existing_event = db.query(AlertEvent).filter(
            AlertEvent.rule_id == rule.id,
            AlertEvent.incident_id == incident.id
        ).first()

        if existing_event:
            continue

        new_event = AlertEvent(
            rule_id=rule.id,
            incident_id=incident.id,
            triggered_at=datetime.now(timezone.utc),
            processing_status="PENDING"
        )

        try:
            db.add(new_event)
            db.commit()
            db.refresh(new_event)

            triggered_events.append({
                "event_id": new_event.id,
                "rule_id": rule.id,
                "rule_name": rule.name,
                "incident_id": incident.id,
                "processing_status": new_event.processing_status
            })

        except IntegrityError:
            # Another request may have created this event
            # at the same time. The unique constraint protects it.
            db.rollback()

            existing_event = db.query(AlertEvent).filter(
                AlertEvent.rule_id == rule.id,
                AlertEvent.incident_id == incident.id
            ).first()

            if existing_event is None:
                raise

    return {
        "incident_id": incident.id,
        "evaluated_rules": len(rules),
        "triggered_count": len(triggered_events),
        "triggered_events": triggered_events
    }
