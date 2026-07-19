from datetime import datetime, timezone
from typing import Optional


def parse_posted_at(value: str) -> Optional[datetime]:
    """Parse an ISO 8601 posted/updated timestamp into a timezone-aware datetime.

    Returns None if the value is missing or not parseable.
    """
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed


def hours_since(value: str) -> Optional[float]:
    """Hours elapsed since the given ISO 8601 timestamp, or None if unparseable."""
    parsed = parse_posted_at(value)
    if parsed is None:
        return None

    delta = datetime.now(timezone.utc) - parsed
    return delta.total_seconds() / 3600
