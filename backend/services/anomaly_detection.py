
from sqlalchemy.orm import Session
from sqlalchemy import func
import numpy as np

from backend.models.log_model import LogEntry


def detect_log_volume_anomalies(
    db: Session,
    threshold: float = 2.5
):

    # Step 1: Retrieve hourly log counts
    hourly_logs = (
        db.query(
            func.strftime(
                "%Y-%m-%d %H:00:00",
                LogEntry.timestamp
            ).label("hour"),

            func.count(LogEntry.id).label("total_logs")
        )
        .group_by("hour")
        .order_by("hour")
        .all()
    )

    # Step 2: Check minimum data requirement
    if len(hourly_logs) < 5:
        return {
            "status": "INSUFFICIENT_DATA",
            "message": "At least 5 hourly intervals are required.",
            "total_intervals": len(hourly_logs),
            "anomalies": []
        }

    # Step 3: Separate historical data from latest hour
    historical_logs = hourly_logs[:-1]
    latest_hour, latest_count = hourly_logs[-1]

    historical_counts = np.array(
        [count for hour, count in historical_logs],
        dtype=float
    )

    # Step 4: Calculate historical baseline
    average = float(np.mean(historical_counts))
    std_dev = float(np.std(historical_counts))

    # Step 5: Handle zero variation
    if std_dev == 0:
        return {
            "status": "NO_VARIATION",
            "average_logs": average,
            "standard_deviation": std_dev,
            "latest_hour": latest_hour,
            "latest_count": latest_count,
            "anomalies": []
        }

    # Step 6: Compare latest hour with historical baseline
    z_score = (latest_count - average) / std_dev

    anomalies = []

    if z_score > threshold:
        anomalies.append({
            "hour": latest_hour,
            "total_logs": latest_count,
            "z_score": round(float(z_score), 3),
            "reason": "Unusually high log volume"
        })

    # Step 7: Return analysis
    return {
        "status": "ANALYSIS_COMPLETED",
        "historical_intervals": len(historical_logs),
        "latest_hour": latest_hour,
        "latest_count": latest_count,
        "average_logs": round(average, 3),
        "standard_deviation": round(std_dev, 3),
        "threshold": threshold,
        "z_score": round(float(z_score), 3),
        "total_anomalies": len(anomalies),
        "anomalies": anomalies
    }

def detect_service_anomalies(
    db: Session,
    threshold: float = 2.5
):

    # Step 1: Retrieve all services
    services = (
        db.query(LogEntry.service)
        .distinct()
        .all()
    )

    service_results = []

    # Step 2: Analyze each service separately
    for (service_name,) in services:

        hourly_logs = (
            db.query(
                func.strftime(
                    "%Y-%m-%d %H:00:00",
                    LogEntry.timestamp
                ).label("hour"),

                func.count(LogEntry.id).label("total_logs")
            )
            .filter(LogEntry.service == service_name)
            .group_by("hour")
            .order_by("hour")
            .all()
        )

        # Step 3: Check minimum data
        if len(hourly_logs) < 5:

            service_results.append({
                "service": service_name,
                "status": "INSUFFICIENT_DATA",
                "total_intervals": len(hourly_logs),
                "anomalies": []
            })

            continue

        # Step 4: Separate historical data
        historical_logs = hourly_logs[:-1]
        latest_hour, latest_count = hourly_logs[-1]

        counts = np.array(
            [count for hour, count in historical_logs],
            dtype=float
        )

        average = float(np.mean(counts))
        std_dev = float(np.std(counts))

        # Step 5: Handle zero variation
        if std_dev == 0:

            service_results.append({
                "service": service_name,
                "status": "NO_VARIATION",
                "latest_hour": latest_hour,
                "latest_count": latest_count,
                "anomalies": []
            })

            continue

        # Step 6: Calculate Z-score
        z_score = (latest_count - average) / std_dev

        anomalies = []

        if z_score > threshold:

            anomalies.append({
                "hour": latest_hour,
                "total_logs": latest_count,
                "z_score": round(float(z_score), 3),
                "reason": "Unusually high service log volume"
            })

        # Step 7: Save service result
        service_results.append({
            "service": service_name,
            "status": "ANOMALY_DETECTED" if anomalies else "NORMAL",
            "latest_hour": latest_hour,
            "latest_count": latest_count,
            "historical_average": round(average, 3),
            "z_score": round(float(z_score), 3),
            "anomalies": anomalies
        })

    return {
        "total_services_analyzed": len(service_results),
        "services": service_results
    }
