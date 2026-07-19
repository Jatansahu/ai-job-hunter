from pathlib import Path
from textwrap import dedent

import pytest

from job_hunter.config.config import Config
from job_hunter.matcher.job_filter import JobFilter
from job_hunter.models.job import Job


@pytest.fixture
def job_filter(tmp_path: Path) -> JobFilter:
    config_path = tmp_path / "companies.yaml"
    config_path.write_text(
        dedent(
            """
            keywords:
              - Data Engineer
            locations:
              - Bangalore
              - Remote
            experience:
              max_years: 3
            """
        )
    )
    return JobFilter(config=Config(config_path=str(config_path)))


def make_job(**overrides) -> Job:
    defaults = dict(
        company="Acme",
        title="Data Engineer",
        location="Bangalore",
        experience="2 Years",
        posted_at="2026-01-01",
        apply_url="https://example.com/job1",
        source="Greenhouse",
    )
    defaults.update(overrides)
    return Job(**defaults)


def test_relevant_when_title_location_and_experience_match(job_filter: JobFilter):
    assert job_filter.is_relevant(make_job()) is True


def test_not_relevant_when_title_does_not_match(job_filter: JobFilter):
    job = make_job(title="Product Manager")

    assert job_filter.is_relevant(job) is False


def test_not_relevant_when_location_does_not_match(job_filter: JobFilter):
    job = make_job(location="Mumbai")

    assert job_filter.is_relevant(job) is False


def test_not_relevant_when_experience_exceeds_max(job_filter: JobFilter):
    job = make_job(experience="5 Years")

    assert job_filter.is_relevant(job) is False


def test_relevant_when_experience_unspecified(job_filter: JobFilter):
    job = make_job(experience="")

    assert job_filter.is_relevant(job) is True


def test_relevant_when_location_is_remote(job_filter: JobFilter):
    job = make_job(location="Remote - India")

    assert job_filter.is_relevant(job) is True


def test_relevant_when_no_freshness_limit_configured(job_filter: JobFilter):
    job = make_job(posted_at="2020-01-01T00:00:00+00:00")

    assert job_filter.is_relevant(job) is True


def test_not_relevant_when_older_than_freshness_window(tmp_path: Path):
    config_path = tmp_path / "companies.yaml"
    config_path.write_text(
        dedent(
            """
            keywords:
              - Data Engineer
            locations:
              - Bangalore
            experience:
              max_years: 3
            freshness_hours: 24
            """
        )
    )
    fresh_filter = JobFilter(config=Config(config_path=str(config_path)))

    job = make_job(posted_at="2020-01-01T00:00:00+00:00")

    assert fresh_filter.is_relevant(job) is False


def test_not_relevant_when_posted_at_unparseable_and_freshness_enabled(tmp_path: Path):
    config_path = tmp_path / "companies.yaml"
    config_path.write_text(
        dedent(
            """
            keywords:
              - Data Engineer
            locations:
              - Bangalore
            experience:
              max_years: 3
            freshness_hours: 24
            """
        )
    )
    fresh_filter = JobFilter(config=Config(config_path=str(config_path)))

    job = make_job(posted_at="")

    assert fresh_filter.is_relevant(job) is False
