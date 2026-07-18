import sys
from pathlib import Path

from loguru import logger

DEFAULT_LOG_PATH = Path("logs/job_hunter.log")


def configure_logging(log_path: Path = DEFAULT_LOG_PATH) -> None:
    """Configure Loguru sinks for console output and persistent file logging.

    Removes any previously configured sinks first, so this is safe to call
    more than once (e.g. across CLI invocations in the same process) without
    duplicating log lines.

    Args:
        log_path: Path to the rotating log file.
    """
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.remove()

    logger.add(sys.stderr, level="INFO", format="<level>{message}</level>")

    logger.add(
        log_path,
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="5 MB",
        retention=5,
        encoding="utf-8",
    )
