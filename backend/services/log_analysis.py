
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.models.log_model import LogEntry


def analyze_log_severity(db: Session):

    # Count logs by severity level
    severity_counts = (
        db.query(
            LogEntry.level,
            func.count(LogEntry.id)
        )
        .group_by(LogEntry.level)
        .all()
    )

    # Count logs by service
    service_counts = (
        db.query(
            LogEntry.service,
            func.count(LogEntry.id)
        )
        .group_by(LogEntry.service)
        .all()
    )

    return {
        "total_logs": db.query(LogEntry).count(),

        "severity_distribution": {
            level: count
            for level, count in severity_counts
        },

        "service_distribution": {
            service: count
            for service, count in service_counts
        }
    }
