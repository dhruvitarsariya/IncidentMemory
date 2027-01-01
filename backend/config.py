
import os
from pathlib import Path

from dotenv import load_dotenv


# Load environment variables from the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if not value or not value.strip():
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Configure it in the project root .env file."
        )

    return value.strip()


ADMIN_USERNAME = get_required_env("ADMIN_USERNAME")
ADMIN_PASSWORD_HASH = get_required_env("ADMIN_PASSWORD_HASH")
SESSION_SECRET = get_required_env("SESSION_SECRET")

SESSION_MAX_AGE_SECONDS = int(
    os.getenv("SESSION_MAX_AGE_SECONDS", "1800")
)

COOKIE_SECURE = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
)

if SESSION_MAX_AGE_SECONDS <= 0:
    raise RuntimeError("SESSION_MAX_AGE_SECONDS must be positive.")

if len(SESSION_SECRET) < 32:
    raise RuntimeError("SESSION_SECRET must contain at least 32 characters.")