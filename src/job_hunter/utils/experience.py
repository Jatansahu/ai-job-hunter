import re
from typing import Optional


def parse_min_experience(experience: str) -> Optional[int]:
    """Extract the minimum number of years from a free-text experience string.

    Examples: "2-4 Years" -> 2, "3 Years" -> 3, "" -> None.

    Args:
        experience: Free-text experience requirement, e.g. from a job posting.

    Returns:
        The minimum year value found, or None if no number could be parsed.
    """
    if not experience:
        return None

    numbers = re.findall(r"\d+", experience)
    if not numbers:
        return None

    return min(map(int, numbers))
