
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.models.log_model import LogEntry


def analyze_logs_over_time(db: Session):

    # Group logs by hour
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

    return {
        "total_time_intervals": len(hourly_logs),

        "hourly_distribution": [
            {
                "hour": hour,
                "total_logs": count
            }
            for hour, count in hourly_logs
        ]
    }




def analyze_log_trend(db: Session):

    # Get hourly log counts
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

    # Check whether enough intervals exist
    if len(hourly_logs) < 2:
        return {
            "message": "Not enough hourly data to calculate a trend",
            "total_intervals": len(hourly_logs)
        }

    # Get the latest two intervals
    previous_hour, previous_count = hourly_logs[-2]
    current_hour, current_count = hourly_logs[-1]

    # Calculate the difference
    change = current_count - previous_count

    # Identify the trend
    if change > 0:
        trend = "INCREASING"

    elif change < 0:
        trend = "DECREASING"

    else:
        trend = "STABLE"

    return {
        "previous_hour": previous_hour,
        "previous_count": previous_count,
        "current_hour": current_hour,
        "current_count": current_count,
        "change": change,
        "trend": trend
    }
