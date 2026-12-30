
from backend.database import SessionLocal
from backend.models.service_dependency_model import ServiceDependency


DEFAULT_DEPENDENCIES = [
    (
        "correlation-test-payment-service",
        "correlation-test-inventory-service"
    ),
    (
        "correlation-test-inventory-service",
        "correlation-test-database-service"
    ),
    (
        "correlation-test-auth-service",
        "correlation-test-identity-provider"
    ),
    (
        "correlation-test-notification-service",
        "correlation-test-message-broker"
    )
]


def seed_dependencies():

    db = SessionLocal()

    try:
        existing_count = db.query(
            ServiceDependency
        ).count()

        if existing_count > 0:
            print(
                "Dependency table is not empty. "
                "Seeding skipped to avoid changing existing data."
            )
            return

        dependencies = [
            ServiceDependency(
                service=service,
                depends_on=depends_on
            )
            for service, depends_on in DEFAULT_DEPENDENCIES
        ]

        db.add_all(dependencies)
        db.commit()

        print(
            f"Successfully seeded {len(dependencies)} "
            "default dependencies."
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_dependencies()
