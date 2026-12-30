
from datetime import datetime, timedelta

from backend.database import SessionLocal
from backend.models.log_model import LogEntry


def generate_test_data():

    db = SessionLocal()

    try:
        # Step 1: Remove only previous test records
        db.query(LogEntry).filter(
            LogEntry.service == "anomaly-test-service"
        ).delete(synchronize_session=False)

        db.commit()

        # Step 2: Define hourly test log counts
        hourly_counts = [10, 12, 11, 13, 45]

        # Step 3: Set five consecutive hourly timestamps
        current_hour = datetime.now().replace(
            minute=0,
            second=0,
            microsecond=0
        )

        start_hour = current_hour - timedelta(hours=5)

        total_inserted = 0

        # Step 4: Generate log records
        for index, count in enumerate(hourly_counts):

            timestamp = start_hour + timedelta(hours=index)

            for number in range(count):

                log = LogEntry(
                    timestamp=timestamp,
                    service="anomaly-test-service",
                    level="INFO",
                    message=f"Controlled test log {number + 1}",
                    source="anomaly-test-generator"
                )

                db.add(log)
                total_inserted += 1

        # Step 5: Save records in SQLite
        db.commit()

        print("Test data generated successfully.")
        print(f"Total records inserted: {total_inserted}")
        print("\nHourly test distribution:")

        for index, count in enumerate(hourly_counts):
            timestamp = start_hour + timedelta(hours=index)
            print(f"{timestamp}: {count} logs")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    generate_test_data()
