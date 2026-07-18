from pathlib import Path
from textwrap import dedent

import pytest

from job_hunter.matcher.resume_matcher import ResumeMatcher
from job_hunter.models.job import Job


@pytest.fixture
def matcher(tmp_path: Path) -> ResumeMatcher:
    resume_path = tmp_path / "resume.yaml"
    resume_path.write_text(
        dedent(
            """
            skills:
              - Python
              - SQL
              - AWS
            preferred_titles:
              - Data Engineer
            preferred_locations:
              - Bangalore
            experience: 2
            """
        )
    )
    return ResumeMatcher(config_path=resume_path)


def make_job(**overrides) -> Job:
    defaults = dict(
        company="Acme",
        title="Data Engineer",
        location="Bangalore",
        experience="1-2 Years",
        posted_at="2026-01-01",
        apply_url="https://example.com/job1",
        source="Greenhouse",
        skills="Python, SQL, AWS",
    )
    defaults.update(overrides)
    return Job(**defaults)


def test_full_match_scores_100(matcher: ResumeMatcher):
    result = matcher.match(make_job())

    assert result.score == 100.0
    assert result.title_score == 25.0
    assert result.skill_score == 40.0
    assert result.location_score == 15.0
    assert result.experience_score == 20.0
    assert result.matched_skills == ["AWS", "Python", "SQL"]
    assert result.missing_skills == []


def test_partial_skill_coverage_is_reflected_in_score_and_missing(matcher: ResumeMatcher):
    result = matcher.match(make_job(skills="Python, SQL, Kafka"))

    assert result.skill_score == pytest.approx(40 * 2 / 3, abs=0.01)
    assert result.matched_skills == ["Python", "SQL"]
    assert result.missing_skills == ["Kafka"]


def test_title_mismatch_scores_zero_title(matcher: ResumeMatcher):
    result = matcher.match(make_job(title="Product Manager"))

    assert result.title_score == 0.0


def test_location_mismatch_scores_zero_location(matcher: ResumeMatcher):
    result = matcher.match(make_job(location="Mumbai"))

    assert result.location_score == 0.0


def test_experience_full_credit_when_candidate_meets_requirement(matcher: ResumeMatcher):
    result = matcher.match(make_job(experience="1 Years"))

    assert result.experience_score == 20.0


def test_experience_partial_credit_when_close(matcher: ResumeMatcher):
    result = matcher.match(make_job(experience="3 Years"))

    assert result.experience_score == 10.0


def test_experience_zero_when_far_below_requirement(matcher: ResumeMatcher):
    result = matcher.match(make_job(experience="5 Years"))

    assert result.experience_score == 0.0


def test_experience_full_credit_when_unspecified(matcher: ResumeMatcher):
    result = matcher.match(make_job(experience=""))

    assert result.experience_score == 20.0


def test_reasoning_mentions_title_and_missing_skills(matcher: ResumeMatcher):
    result = matcher.match(make_job(title="Product Manager", skills="Python, Kafka"))

    assert "does not match any preferred title" in result.reasoning
    assert "Missing skills: Kafka" in result.reasoning


def test_config_path_missing_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        ResumeMatcher(config_path=tmp_path / "does_not_exist.yaml")
