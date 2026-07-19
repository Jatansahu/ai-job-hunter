import inspect
from pathlib import Path
from textwrap import dedent
from unittest.mock import Mock

import pytest

from job_hunter.config.config import Config
from job_hunter.models.job import Job
from job_hunter.scrapers.manager import DEFAULT_MAX_RETRIES, DEFAULT_MAX_WORKERS, ScrapeTask, ScraperManager


@pytest.fixture
def manager(tmp_path: Path) -> ScraperManager:
    config_path = tmp_path / "companies.yaml"
    config_path.write_text(dedent("""keywords: []\n"""))
    return ScraperManager(config=Config(config_path=str(config_path)), max_workers=4, max_retries=1)


def make_job(apply_url: str, posted_at: str = "2026-01-01") -> Job:
    return Job(
        company="Acme",
        title="Data Engineer",
        location="Bangalore",
        experience="2 Years",
        posted_at=posted_at,
        apply_url=apply_url,
        source="Greenhouse",
    )


def test_default_max_workers_and_retries():
    signature = inspect.signature(ScraperManager.__init__)

    assert signature.parameters["max_workers"].default == DEFAULT_MAX_WORKERS
    assert signature.parameters["max_retries"].default == DEFAULT_MAX_RETRIES


def test_max_workers_and_retries_are_configurable(manager: ScraperManager):
    assert manager.max_workers == 4
    assert manager.max_retries == 1


def test_scrape_all_aggregates_results_from_successful_tasks(manager: ScraperManager):
    tasks = [
        ScrapeTask(source="Greenhouse", company="acme", scrape=lambda: [make_job("https://example.com/1")]),
        ScrapeTask(source="Lever", company="beta", scrape=lambda: [make_job("https://example.com/2")]),
    ]
    manager._build_tasks = lambda: tasks

    jobs = manager.scrape_all()

    assert {job.apply_url for job in jobs} == {"https://example.com/1", "https://example.com/2"}


def test_scrape_all_skips_task_that_fails_after_all_retries(manager: ScraperManager):
    failing_scrape = Mock(side_effect=RuntimeError("HTTP 404 for 'gone'"))
    tasks = [
        ScrapeTask(source="Greenhouse", company="gone", scrape=failing_scrape),
        ScrapeTask(source="Greenhouse", company="acme", scrape=lambda: [make_job("https://example.com/1")]),
    ]
    manager._build_tasks = lambda: tasks

    jobs = manager.scrape_all()

    assert [job.apply_url for job in jobs] == ["https://example.com/1"]
    assert failing_scrape.call_count == manager.max_retries + 1


def test_scrape_with_retry_succeeds_after_transient_failure(manager: ScraperManager):
    flaky_scrape = Mock(side_effect=[RuntimeError("transient"), [make_job("https://example.com/1")]])
    task = ScrapeTask(source="Greenhouse", company="flaky", scrape=flaky_scrape)

    result = manager._scrape_with_retry(task)

    assert [job.apply_url for job in result] == ["https://example.com/1"]
    assert flaky_scrape.call_count == 2


def test_scrape_with_retry_raises_after_exhausting_attempts(manager: ScraperManager):
    manager.max_retries = 0
    always_fails = Mock(side_effect=RuntimeError("permanent failure"))
    task = ScrapeTask(source="Greenhouse", company="broken", scrape=always_fails)

    with pytest.raises(RuntimeError, match="permanent failure"):
        manager._scrape_with_retry(task)

    assert always_fails.call_count == 1


def test_no_cap_applied_when_not_configured(manager: ScraperManager):
    jobs = [make_job(f"https://example.com/{i}") for i in range(5)]

    assert manager._apply_company_cap(jobs) == jobs


def test_cap_keeps_most_recently_posted_jobs(tmp_path: Path):
    config_path = tmp_path / "companies.yaml"
    config_path.write_text(dedent("""
        keywords: []
        max_jobs_per_company: 2
    """))
    capped_manager = ScraperManager(config=Config(config_path=str(config_path)))

    jobs = [
        make_job("https://example.com/old", posted_at="2024-01-01T00:00:00+00:00"),
        make_job("https://example.com/newest", posted_at="2026-06-01T00:00:00+00:00"),
        make_job("https://example.com/middle", posted_at="2025-06-01T00:00:00+00:00"),
    ]

    result = capped_manager._apply_company_cap(jobs)

    assert [job.apply_url for job in result] == [
        "https://example.com/newest",
        "https://example.com/middle",
    ]


def test_cap_treats_unparseable_posted_at_as_oldest(tmp_path: Path):
    config_path = tmp_path / "companies.yaml"
    config_path.write_text(dedent("""
        keywords: []
        max_jobs_per_company: 1
    """))
    capped_manager = ScraperManager(config=Config(config_path=str(config_path)))

    jobs = [
        make_job("https://example.com/unknown", posted_at=""),
        make_job("https://example.com/known", posted_at="2026-01-01T00:00:00+00:00"),
    ]

    result = capped_manager._apply_company_cap(jobs)

    assert [job.apply_url for job in result] == ["https://example.com/known"]
