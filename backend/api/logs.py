
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models.incident import LogRecord
from backend.models.log_model import LogEntry

router = APIRouter()


# Database session dependency
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# Receive and store a log
@router.post("/logs")
def receive_log(
    log: LogRecord,
    db: Session = Depends(get_db)
):
    new_log = LogEntry(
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
        "received_log": log
    }


# Retrieve stored logs
@router.get("/logs")
def get_logs(db: Session = Depends(get_db)):

    logs = db.query(LogEntry).order_by(LogEntry.id).all()

    return {
        "total_logs": len(logs),
        "logs": [
            {
                "id": log.id,
                "timestamp": log.timestamp,
                "service": log.service,
                "level": log.level,
                "message": log.message,
                "source": log.source
            }
            for log in logs
        ]
    }
