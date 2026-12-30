
from datetime import timedelta

from sqlalchemy.orm import Session

from backend.models.incident_model import Incident


def correlate_incidents(
    db: Session,
    time_window_minutes: int = 15
):

    # Step 1: Validate the time window
    if time_window_minutes <= 0:
        raise ValueError(
            "Time window must be greater than zero."
        )

    # Step 2: Retrieve incidents from the database
    incidents = (
        db.query(Incident)
        .order_by(Incident.detected_at.asc())
        .all()
    )

    # Step 3: Handle insufficient data
    if len(incidents) < 2:
        return {
            "status": "INSUFFICIENT_DATA",
            "total_incidents_analyzed": len(incidents),
            "correlation_groups_found": 0,
            "correlation_groups": []
        }

    # Step 4: Prepare the correlation window
    time_window = timedelta(
        minutes=time_window_minutes
    )

    correlation_groups = []
    current_group = []

    # Step 5: Group incidents by time proximity
    for incident in incidents:

        if not current_group:

            current_group.append(incident)
            continue

        first_incident_time = (
            current_group[0].detected_at
        )

        time_difference = (
            incident.detected_at - first_incident_time
        )

        if time_difference <= time_window:

            current_group.append(incident)

        else:

            # Save group only when it contains
            # at least two incidents
            if len(current_group) >= 2:

                correlation_groups.append(
                    build_correlation_group(
                        current_group,
                        time_window_minutes
                    )
                )

            # Start a new group
            current_group = [incident]

    # Step 6: Process the final group
    if len(current_group) >= 2:

        correlation_groups.append(
            build_correlation_group(
                current_group,
                time_window_minutes
            )
        )

    # Step 7: Return correlation results
    return {
        "status": "ANALYSIS_COMPLETED",
        "total_incidents_analyzed": len(incidents),
        "time_window_minutes": time_window_minutes,
        "correlation_groups_found": len(correlation_groups),
        "correlation_groups": correlation_groups
    }


def build_correlation_group(
    incidents,
    time_window_minutes
):

    # Step 1: Get first and last incident times
    timestamps = [
        incident.detected_at
        for incident in incidents
    ]

    first_time = min(timestamps)
    last_time = max(timestamps)

    # Step 2: Calculate total time span
    time_span_seconds = (
        last_time - first_time
    ).total_seconds()

    time_span_minutes = time_span_seconds / 60

    # Step 3: Calculate a simple temporal score
    correlation_score = round(
        max(
            0,
            1 - (time_span_minutes / time_window_minutes)
        ),
        3
    )

    # Step 4: Return group details
    return {
        "incident_ids": [
            incident.id
            for incident in incidents
        ],

        "services": [
            incident.service
            for incident in incidents
        ],

        "incident_types": [
            incident.anomaly_type
            for incident in incidents
        ],

        "total_incidents": len(incidents),

        "first_detected_at": first_time.isoformat(),

        "last_detected_at": last_time.isoformat(),

        "time_span_minutes": round(
            time_span_minutes,
            2
        ),

        "time_window_minutes": time_window_minutes,

        "temporal_correlation_score": correlation_score,

        "correlation_basis": "TEMPORAL_PROXIMITY_ONLY",

        "root_cause_confirmed": False
    }
