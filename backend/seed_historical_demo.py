
from datetime import datetime

from backend.database import SessionLocal
from backend.models.incident_model import Incident


DEMO_SERVICE = "correlation-test-auth-service"
DEMO_ANOMALY = "AUTH_FAILURE"
DEMO_MARKER = "HISTORICAL-DEMO-AUTH-2027"


def seed_historical_demo():
    db = SessionLocal()

    try:
        # Verify that the existing incident #4 is our expected anchor.
        anchor = (
            db.query(Incident)
            .filter(
                Incident.service == DEMO_SERVICE,
                Incident.anomaly_type == DEMO_ANOMALY,
                Incident.detected_at == datetime(2026, 12, 29, 10, 8)
            )
            .first()
        )

        if anchor is None:
            raise RuntimeError(
                "Expected authentication incident at "
                "2026-12-29 10:08 was not found. "
                "No demo records were created."
            )

        demo_records = [
            {
                "title": "Historical authentication failures - Demo 1",
                "detected_at": datetime(2026, 12, 29, 8, 8),
                "status": "RESOLVED",
                "observed_value": 12.0,
                "baseline_value": 4.0,
                "z_score": 3.5,
            },
            {
                "title": "Historical authentication failures - Demo 2",
                "detected_at": datetime(2026, 12, 29, 9, 8),
                "status": "INVESTIGATING",
                "observed_value": 16.0,
                "baseline_value": 4.0,
                "z_score": 4.2,
            }
        ]

        created_count = 0

        for record in demo_records:
            description = (
                f"Synthetic historical demonstration record. "
                f"{DEMO_MARKER}"
            )

            existing = (
    db.query(Incident)
    .filter(
        Incident.service == DEMO_SERVICE,
        Incident.anomaly_type == DEMO_ANOMALY,
        Incident.detected_at == record["detected_at"],
        Incident.title == record["title"],
    )
    .first()
)

            if existing:
                print(
                    f"Already exists: {record['title']} "
                    f"(Incident #{existing.id})"
                )
                continue

            incident = Incident(
                title=record["title"],
                service=DEMO_SERVICE,
                severity="MEDIUM",
                anomaly_type=DEMO_ANOMALY,
                description=description,
                detected_at=record["detected_at"],
                status=record["status"],
                observed_value=record["observed_value"],
                baseline_value=record["baseline_value"],
                z_score=record["z_score"],
            )

            db.add(incident)
            created_count += 1

        db.commit()

        print("\nHistorical demo seeding completed.")
        print(f"New records created: {created_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_historical_demo()
