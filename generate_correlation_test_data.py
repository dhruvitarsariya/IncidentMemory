
from datetime import datetime

from backend.database import SessionLocal
from backend.models.incident_model import Incident


def generate_correlation_test_data():

    db = SessionLocal()

    try:
        # Step 1: Remove only previous correlation test records
        db.query(Incident).filter(
            Incident.service.like("correlation-test-%")
        ).delete(synchronize_session=False)

        db.commit()

        # Step 2: Define controlled test incidents
        test_incidents = [
            {
                "service": "correlation-test-payment-service",
                "title": "Payment processing failure",
                "severity": "HIGH",
                "anomaly_type": "PAYMENT_FAILURE",
                "description": "Synthetic test: payment processing failures.",
                "detected_at": datetime(2026, 12, 29, 10, 0),
                "observed_value": 25,
                "baseline_value": 3,
                "z_score": 7.2
            },
            {
                "service": "correlation-test-inventory-service",
                "title": "Database timeout detected",
                "severity": "HIGH",
                "anomaly_type": "DATABASE_TIMEOUT",
                "description": "Synthetic test: inventory database timeouts.",
                "detected_at": datetime(2026, 12, 29, 9, 55),
                "observed_value": 18,
                "baseline_value": 2,
                "z_score": 6.5
            },
            {
                "service": "correlation-test-auth-service",
                "title": "Authentication failures",
                "severity": "MEDIUM",
                "anomaly_type": "AUTH_FAILURE",
                "description": "Synthetic test: authentication failures.",
                "detected_at": datetime(2026, 12, 29, 10, 8),
                "observed_value": 15,
                "baseline_value": 4,
                "z_score": 4.8
            },
            {
                "service": "correlation-test-notification-service",
                "title": "Notification delivery delay",
                "severity": "MEDIUM",
                "anomaly_type": "NOTIFICATION_DELAY",
                "description": "Synthetic test: notification delivery delay.",
                "detected_at": datetime(2026, 12, 29, 14, 0),
                "observed_value": 12,
                "baseline_value": 3,
                "z_score": 4.1
            }
        ]

        # Step 3: Insert test incidents
        for item in test_incidents:

            incident = Incident(
                title=item["title"],
                service=item["service"],
                severity=item["severity"],
                anomaly_type=item["anomaly_type"],
                description=item["description"],
                detected_at=item["detected_at"],
                status="OPEN",
                observed_value=item["observed_value"],
                baseline_value=item["baseline_value"],
                z_score=item["z_score"]
            )

            db.add(incident)

        # Step 4: Commit records
        db.commit()

        print("Correlation test data generated successfully.")
        print(f"Total test incidents: {len(test_incidents)}")

        print("\nInserted incidents:")

        for item in test_incidents:
            print(
                f"{item['service']} | "
                f"{item['detected_at']} | "
                f"{item['anomaly_type']}"
            )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    generate_correlation_test_data()
