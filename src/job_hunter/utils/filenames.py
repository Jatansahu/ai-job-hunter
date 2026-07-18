import re


def sanitize_filename(value: str) -> str:
    """Convert a string into a safe, filesystem-friendly filename fragment.

    Lowercases the input, replaces whitespace with underscores, and strips
    any character that is not alphanumeric, an underscore, or a hyphen.

    Args:
        value: The raw string to sanitize (e.g. a company or job title).

    Returns:
        A sanitized string safe to use as part of a filename.
    """
    value = value.strip().lower()
    value = re.sub(r"\s+", "_", value)
    value = re.sub(r"[^a-z0-9_-]", "", value)
    return value or "untitled"
