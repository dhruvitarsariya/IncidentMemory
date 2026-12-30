
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.services.log_analysis import analyze_log_severity
from backend.models.log_model import LogEntry
from sqlalchemy import func, case
from backend.services.time_analysis import analyze_logs_over_time
from backend.services.time_analysis import analyze_log_trend
from backend.services.anomaly_detection import (
    detect_log_volume_anomalies,
    detect_service_anomalies
)
router = APIRouter()


# Database session dependency
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# Analyze stored logs
@router.get("/analysis/summary")
def get_analysis_summary(db: Session = Depends(get_db)):

    return analyze_log_severity(db)
# Find high-severity log records
@router.get("/analysis/alerts")
def get_high_severity_logs(db: Session = Depends(get_db)):

    alerts = (
        db.query(LogEntry)
        .filter(
            LogEntry.level.in_(["ERROR", "CRITICAL"])
        )
        .order_by(LogEntry.id)
        .all()
    )

    return {
        "total_alerts": len(alerts),
        "alerts": [
            {
                "id": log.id,
                "timestamp": log.timestamp,
                "service": log.service,
                "level": log.level,
                "message": log.message,
                "source": log.source
            }
            for log in alerts
        ]
    } 
# Analyze health status of each service
@router.get("/analysis/service-health")
def get_service_health(db: Session = Depends(get_db)):

    service_stats = (
        db.query(
            LogEntry.service,
            func.count(LogEntry.id).label("total_logs"),

            func.sum(
                case(
                    (LogEntry.level == "INFO", 1),
                    else_=0
                )
            ).label("info_count"),

            func.sum(
                case(
                    (LogEntry.level == "WARNING", 1),
                    else_=0
                )
            ).label("warning_count"),

            func.sum(
                case(
                    (LogEntry.level == "ERROR", 1),
                    else_=0
                )
            ).label("error_count"),

            func.sum(
                case(
                    (LogEntry.level == "CRITICAL", 1),
                    else_=0
                )
            ).label("critical_count")
        )
        .group_by(LogEntry.service)
        .all()
    )

    results = []

    for service, total, infos, warnings, errors, criticals in service_stats:

        if criticals > 0:
            status = "CRITICAL"

        elif errors > 0:
            status = "DEGRADED"

        elif warnings > 0:
            status = "WARNING"

        else:
            status = "HEALTHY"

        results.append({
            "service": service,
            "total_logs": total,
            "info_count": infos,
            "warning_count": warnings,
            "error_count": errors,
            "critical_count": criticals,
            "status": status
        })

    return {
        "total_services": len(results),
        "services": results
    }

# Analyze log activity over time
@router.get("/analysis/time-distribution")
def get_time_distribution(db: Session = Depends(get_db)):

    return analyze_logs_over_time(db)

# Analyze log activity trends
@router.get("/analysis/trend")
def get_log_trend(db: Session = Depends(get_db)):

    return analyze_log_trend(db)

# Detect unusual log volume
@router.get("/analysis/anomalies")
def get_log_anomalies(
    threshold: float = 2.5,
    db: Session = Depends(get_db)
):

    return detect_log_volume_anomalies(
        db=db,
        threshold=threshold
    )
@router.get("/analysis/service-anomalies")
def get_service_anomalies(
    threshold: float = 2.5,
    db: Session = Depends(get_db)
):
    return detect_service_anomalies(
        db=db,
        threshold=threshold
    )