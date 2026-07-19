from unittest.mock import Mock, patch

import pytest
import requests

from job_hunter.scrapers.greenhouse_scraper import GreenhouseScraper


def test_scrape_returns_jobs_on_success():
    fake_response = Mock(status_code=200)
    fake_response.json.return_value = {
        "jobs": [
            {
                "title": "Data Engineer",
                "location": {"name": "Bangalore"},
                "updated_at": "2026-01-01T00:00:00Z",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
            }
        ]
    }

    with patch("job_hunter.scrapers.greenhouse_scraper.requests.get", return_value=fake_response):
        jobs = GreenhouseScraper("acme").scrape()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.company == "Acme"
    assert job.title == "Data Engineer"
    assert job.location == "Bangalore"
    assert job.apply_url == "https://boards.greenhouse.io/acme/jobs/1"
    assert job.source == "Greenhouse"


def test_scrape_prefers_first_published_over_updated_at():
    fake_response = Mock(status_code=200)
    fake_response.json.return_value = {
        "jobs": [
            {
                "title": "Data Engineer",
                "location": {"name": "Bangalore"},
                "updated_at": "2026-07-13T00:00:00Z",
                "first_published": "2026-06-02T00:00:00Z",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
            }
        ]
    }

    with patch("job_hunter.scrapers.greenhouse_scraper.requests.get", return_value=fake_response):
        jobs = GreenhouseScraper("acme").scrape()

    assert jobs[0].posted_at == "2026-06-02T00:00:00Z"


def test_scrape_falls_back_to_updated_at_when_first_published_missing():
    fake_response = Mock(status_code=200)
    fake_response.json.return_value = {
        "jobs": [
            {
                "title": "Data Engineer",
                "location": {"name": "Bangalore"},
                "updated_at": "2026-07-13T00:00:00Z",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
            }
        ]
    }

    with patch("job_hunter.scrapers.greenhouse_scraper.requests.get", return_value=fake_response):
        jobs = GreenhouseScraper("acme").scrape()

    assert jobs[0].posted_at == "2026-07-13T00:00:00Z"


def test_scrape_extracts_experience_from_html_content():
    fake_response = Mock(status_code=200)
    fake_response.json.return_value = {
        "jobs": [
            {
                "title": "Data Engineer",
                "location": {"name": "Bangalore"},
                "updated_at": "2026-01-01T00:00:00Z",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
                "content": "&lt;p&gt;We need 3-5 years of experience with Python.&lt;/p&gt;",
            }
        ]
    }

    with patch("job_hunter.scrapers.greenhouse_scraper.requests.get", return_value=fake_response):
        jobs = GreenhouseScraper("acme").scrape()

    assert jobs[0].experience == "3-5 Years"
    assert "3-5 years of experience with Python" in jobs[0].description


def test_scrape_experience_not_specified_when_no_content():
    fake_response = Mock(status_code=200)
    fake_response.json.return_value = {
        "jobs": [
            {
                "title": "Data Engineer",
                "location": {"name": "Bangalore"},
                "updated_at": "2026-01-01T00:00:00Z",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
            }
        ]
    }

    with patch("job_hunter.scrapers.greenhouse_scraper.requests.get", return_value=fake_response):
        jobs = GreenhouseScraper("acme").scrape()

    assert jobs[0].experience == "Not Specified"


def test_scrape_raises_on_non_200_status():
    fake_response = Mock(status_code=404)

    with patch("job_hunter.scrapers.greenhouse_scraper.requests.get", return_value=fake_response):
        with pytest.raises(RuntimeError, match="404"):
            GreenhouseScraper("acme").scrape()


def test_scrape_propagates_request_exceptions():
    with patch(
        "job_hunter.scrapers.greenhouse_scraper.requests.get",
        side_effect=requests.exceptions.ConnectionError("network down"),
    ):
        with pytest.raises(requests.exceptions.ConnectionError):
            GreenhouseScraper("acme").scrape()
