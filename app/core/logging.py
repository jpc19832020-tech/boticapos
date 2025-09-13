from loguru import logger
import os
import sys
from app.core.config import settings


def setup_logging():
    """Configure Loguru sinks for file and stderr with rotation/retention."""
    # Resolve log location
    base_dir = getattr(settings, "BASE_DATA_DIR", os.getcwd())
    log_dir = os.path.join(base_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file_path = os.path.join(log_dir, "pos_botica.log")

    logger.remove()
    # File sink
    logger.add(
        log_file_path,
        rotation="10 MB",
        retention="7 days",
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="{time} {level} {message}",
    )
    # Console sink
    logger.add(
        sys.stderr,
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="<green>{time}</green> <level>{level}</level> <cyan>{message}</cyan>",
    )
    logger.info("Logging configured.")
