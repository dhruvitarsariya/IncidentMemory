from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.database import SessionLocal
from backend.models.alert_model import AlertRule, AlertEvent
from backend.schemas.alert import AlertRuleCreate, AlertRuleUpdate
from backend.services.notification_service import (
    get_notifications,
    mark_notification_as_read
)

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def serialize_rule(rule):
    return {
        "id": rule.id,
        "name": rule.name,
        "severity": rule.severity,
        "service": rule.service,
        "anomaly_type": rule.anomaly_type,
        "enabled": rule.enabled,
        "created_at": rule.created_at.isoformat()
    }


@router.post("/alerts/rules", status_code=201)
def create_alert_rule(
    rule: AlertRuleCreate,
    db: Session = Depends(get_db)
):
    name = rule.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="Rule name cannot be empty."
        )

    existing = db.query(AlertRule).filter(
        AlertRule.name == name
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="An alert rule with this name already exists."
        )

    new_rule = AlertRule(
        name=name,
        severity=rule.severity,
        service=rule.service.strip() if rule.service else None,
        anomaly_type=(
            rule.anomaly_type.strip()
            if rule.anomaly_type else None
        ),
        enabled=rule.enabled
    )

    db.add(new_rule)

    try:
        db.commit()
        db.refresh(new_rule)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An alert rule with this name already exists."
        )

    return {
        "message": "Alert rule created successfully",
        "rule": serialize_rule(new_rule)
    }


@router.get("/alerts/rules")
def get_alert_rules(
    db: Session = Depends(get_db)
):
    rules = (
        db.query(AlertRule)
        .order_by(AlertRule.id)
        .all()
    )

    return {
        "total_rules": len(rules),
        "rules": [serialize_rule(rule) for rule in rules]
    }


@router.get("/alerts/rules/{rule_id}")
def get_alert_rule(
    rule_id: int,
    db: Session = Depends(get_db)
):
    rule = db.query(AlertRule).filter(
        AlertRule.id == rule_id
    ).first()

    if rule is None:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    return {"rule": serialize_rule(rule)}


@router.put("/alerts/rules/{rule_id}")
def update_alert_rule(
    rule_id: int,
    update: AlertRuleUpdate,
    db: Session = Depends(get_db)
):
    rule = db.query(AlertRule).filter(
        AlertRule.id == rule_id
    ).first()

    if rule is None:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    name = update.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="Rule name cannot be empty."
        )

    duplicate = db.query(AlertRule).filter(
        AlertRule.name == name,
        AlertRule.id != rule_id
    ).first()

    if duplicate:
        raise HTTPException(
            status_code=409,
            detail="An alert rule with this name already exists."
        )

    rule.name = name
    rule.severity = update.severity
    rule.service = update.service.strip() if update.service else None
    rule.anomaly_type = (
        update.anomaly_type.strip()
        if update.anomaly_type else None
    )
    rule.enabled = update.enabled

    db.commit()
    db.refresh(rule)

    return {
        "message": "Alert rule updated successfully",
        "rule": serialize_rule(rule)
    }


@router.patch("/alerts/rules/{rule_id}/enabled")
def set_alert_rule_enabled(
    rule_id: int,
    enabled: bool,
    db: Session = Depends(get_db)
):
    rule = db.query(AlertRule).filter(
        AlertRule.id == rule_id
    ).first()

    if rule is None:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    rule.enabled = enabled

    db.commit()
    db.refresh(rule)

    return {
        "message": "Alert rule status updated successfully",
        "rule_id": rule.id,
        "enabled": rule.enabled
    }


@router.delete("/alerts/rules/{rule_id}")
def delete_alert_rule(
    rule_id: int,
    db: Session = Depends(get_db)
):
    rule = db.query(AlertRule).filter(
        AlertRule.id == rule_id
    ).first()

    if rule is None:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    existing_events = db.query(AlertEvent).filter(
        AlertEvent.rule_id == rule_id
    ).first()

    if existing_events:
        raise HTTPException(
            status_code=409,
            detail=(
                "This rule has alert history and cannot be deleted. "
                "Disable it instead."
            )
        )

    deleted_rule = serialize_rule(rule)

    db.delete(rule)
    db.commit()

    return {
        "message": "Alert rule deleted successfully",
        "deleted_rule": deleted_rule
    }


@router.get("/alerts/events")
def get_alert_events(
    db: Session = Depends(get_db)
):
    events = (
        db.query(AlertEvent)
        .order_by(AlertEvent.triggered_at.desc())
        .all()
    )

    return {
        "total_events": len(events),
        "events": [
            {
                "id": event.id,
                "rule_id": event.rule_id,
                "incident_id": event.incident_id,
                "triggered_at": event.triggered_at.isoformat(),
                "processing_status": event.processing_status
            }
            for event in events
        ]
    }
@router.get("/notifications")
def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db)
):
    return get_notifications(
        db=db,
        unread_only=unread_only
    )


@router.patch("/notifications/{notification_id}/read")
def read_notification(
    notification_id: int,
    db: Session = Depends(get_db)
):
    result = mark_notification_as_read(
        db=db,
        notification_id=notification_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Notification not found."
        )

    if result["status"] != "READ":
        raise HTTPException(
            status_code=409,
            detail="Notification cannot be marked as read."
        )

    return {
        "message": "Notification marked as read.",
        **result
    }