from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.models.alert_model import AlertEvent, AlertRule
from backend.models.incident_model import Incident


def get_notifications(
    db: Session,
    unread_only: bool = False
) -> dict:
    """
    Retrieve in-app notifications with their incident and rule details.
    """

    query = (
        db.query(AlertEvent, AlertRule, Incident)
        .join(AlertRule, AlertEvent.rule_id == AlertRule.id)
        .join(Incident, AlertEvent.incident_id == Incident.id)
    )

    if unread_only:
        query = query.filter(
            AlertEvent.processing_status == "PENDING"
        )

    results = query.order_by(
        AlertEvent.triggered_at.desc(),
        AlertEvent.id.desc()
    ).all()

    notifications = []

    for event, rule, incident in results:
        notifications.append({
            "id": event.id,
            "rule_id": rule.id,
            "rule_name": rule.name,
            "incident_id": incident.id,
            "incident_title": incident.title,
            "service": incident.service,
            "severity": incident.severity,
            "anomaly_type": incident.anomaly_type,
            "message": (
                f"{incident.severity} incident detected "
                f"for {incident.service}: {incident.title}"
            ),
            "status": event.processing_status,
            "triggered_at": event.triggered_at.isoformat(),
            "read_at": (
                event.processed_at.isoformat()
                if event.processed_at else None
            )
        })

    unread_count = sum(
        1 for notification in notifications
        if notification["status"] == "PENDING"
    )

    return {
        "total_notifications": len(notifications),
        "unread_count": unread_count,
        "notifications": notifications
    }


def mark_notification_as_read(
    db: Session,
    notification_id: int
) -> dict | None:
    """
    Mark a pending notification as read.
    """

    event = db.query(AlertEvent).filter(
        AlertEvent.id == notification_id
    ).with_for_update().first()

    if event is None:
        return None

    if event.processing_status == "READ":
        return {
            "notification_id": event.id,
            "status": "READ",
            "read_at": (
                event.processed_at.isoformat()
                if event.processed_at else None
            ),
            "already_read": True
        }

    if event.processing_status != "PENDING":
        return {
            "notification_id": event.id,
            "status": event.processing_status,
            "already_read": False
        }

    now = datetime.now(timezone.utc)

    event.processing_status = "READ"
    event.processed_at = now
    event.failure_reason = None

    db.commit()
    db.refresh(event)

    return {
        "notification_id": event.id,
        "status": event.processing_status,
        "read_at": event.processed_at.isoformat(),
        "already_read": False
    }