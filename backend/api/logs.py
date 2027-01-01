from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models.incident import LogRecord
from backend.models.log_model import LogEntry

router = APIRouter()


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@router.post("/logs")
def receive_log(
    log: LogRecord,
    db: Session = Depends(get_db)
):
    event_id = str(log.event_id)

    # Prevent duplicate event ingestion
    existing_log = db.query(LogEntry).filter(
        LogEntry.event_id == event_id
    ).first()

    if existing_log:
        return {
            "message": "Log already received",
            "log_id": existing_log.id,
            "duplicate": True
        }

    new_log = LogEntry(
        event_id=event_id,
        timestamp=log.timestamp,
        service=log.service,
        level=log.level,
        message=log.message,
        source=log.source
    )

    db.add(new_log)
    db.commit()
    db.refresh(new_log)

    return {
        "message": "Log stored successfully",
        "log_id": new_log.id,
        "duplicate": False,
        "received_log": log
    }


@router.get("/logs")
def get_logs(db: Session = Depends(get_db)):

    logs = db.query(LogEntry).order_by(LogEntry.id).all()

    return {
        "total_logs": len(logs),
        "logs": [
            {
                "id": log.id,
                "event_id": log.event_id,
                "timestamp": log.timestamp,
                "service": log.service,
                "level": log.level,
                "message": log.message,
                "source": log.source
            }
            for log in logs
        ]
    }