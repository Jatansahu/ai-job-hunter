import pytest

from job_hunter.utils.experience import extract_experience_from_text


@pytest.mark.parametrize(
    "text,expected",
    [
        ("We need 3-5 years of experience.", "3-5 Years"),
        ("Looking for someone with 5+ years of experience.", "5+ Years"),
        ("Minimum of 4 years in data engineering required.", "4+ Years"),
        ("At least 2 years experience with SQL.", "2+ Years"),
        ("Ideal candidate has 3 years of experience.", "3 Years"),
        ("", "Not Specified"),
        ("This role has no experience requirement mentioned.", "Not Specified"),
    ],
)
def test_extract_experience_from_text(text, expected):
    assert extract_experience_from_text(text) == expected


def test_does_not_infer_experience_from_seniority_keyword_alone():
    text = "We're hiring a Senior Data Engineer to lead our platform team."

    assert extract_experience_from_text(text) == "Not Specified"


def test_range_pattern_takes_priority_over_plain_number():
    text = "3-5 years of experience, with 10 years being a huge plus."

    assert extract_experience_from_text(text) == "3-5 Years"
