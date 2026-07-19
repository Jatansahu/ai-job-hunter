import re
from typing import Optional

NOT_SPECIFIED = "Not Specified"

_RANGE_PATTERN = re.compile(r"(\d+)\s*(?:-|–|to)\s*(\d+)\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)
_PLUS_PATTERN = re.compile(r"(\d+)\s*\+\s*(?:years?|yrs?)\b", re.IGNORECASE)
_MINIMUM_PATTERN = re.compile(
    r"(?:minimum|at least)\s+(?:of\s+)?(\d+)\s*(?:years?|yrs?)\b", re.IGNORECASE
)
_PLAIN_PATTERN = re.compile(r"(\d+)\s*(?:years?|yrs?)\b", re.IGNORECASE)


def extract_experience_from_text(text: str) -> str:
    """Extract an explicit years-of-experience requirement from job description text.

    Only reacts to explicit numeric mentions ("3-5 years", "5+ years", "minimum
    of 2 years"). Seniority wording alone (e.g. "Senior", "Staff") is
    deliberately NOT used to infer a number — that would be guessing a
    requirement the posting never actually stated.

    Args:
        text: Plain-text job description (or any free text) to scan.

    Returns:
        A string like "3-5 Years", "5+ Years", "3 Years", or "Not Specified"
        if no explicit number was found.
    """
    if not text:
        return NOT_SPECIFIED

    range_match = _RANGE_PATTERN.search(text)
    if range_match:
        return f"{range_match.group(1)}-{range_match.group(2)} Years"

    plus_match = _PLUS_PATTERN.search(text)
    if plus_match:
        return f"{plus_match.group(1)}+ Years"

    minimum_match = _MINIMUM_PATTERN.search(text)
    if minimum_match:
        return f"{minimum_match.group(1)}+ Years"

    plain_match = _PLAIN_PATTERN.search(text)
    if plain_match:
        return f"{plain_match.group(1)} Years"

    return NOT_SPECIFIED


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
