"""
Logging configuration.

Replaces the notebook's `print()` statements with structured, leveled
logging. Call `configure_logging()` once at application startup
(see `app.main`); every other module just does
`logger = logging.getLogger(__name__)`.
"""

import logging
import sys

from app.core.config import Settings


_LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(settings: Settings) -> None:
    """Configure the root logger for the whole application process.

    Args:
        settings: Application settings, used for the configured log level.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)

    # Avoid duplicate handlers if configure_logging() is called more than
    # once (e.g. under a test runner that re-imports the app).
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))
    root_logger.addHandler(handler)

    # Quiet down noisy third-party loggers unless we're in DEBUG mode.
    if settings.LOG_LEVEL != "DEBUG":
        for noisy_logger in ("httpx", "httpcore", "chromadb", "urllib3"):
            logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging configured (level=%s, env=%s)",
        settings.LOG_LEVEL,
        settings.APP_ENV,
    )
