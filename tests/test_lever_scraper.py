from unittest.mock import Mock, patch

import pytest
import requests

from job_hunter.scrapers.lever_scraper import LeverScraper


def test_scrape_returns_jobs_on_success():
    fake_response = Mock(status_code=200)
    fake_response.json.return_value = [
        {
            "text": "Analytics Engineer",
            "categories": {"location": "Remote"},
            "hostedUrl": "https://jobs.lever.co/acme/1",
        }
    ]

    with patch("job_hunter.scrapers.lever_scraper.requests.get", return_value=fake_response):
        jobs = LeverScraper("acme").scrape()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.company == "Acme"
    assert job.title == "Analytics Engineer"
    assert job.location == "Remote"
    assert job.apply_url == "https://jobs.lever.co/acme/1"
    assert job.source == "Lever"


def test_scrape_raises_on_non_200_status():
    fake_response = Mock(status_code=404)

    with patch("job_hunter.scrapers.lever_scraper.requests.get", return_value=fake_response):
        with pytest.raises(RuntimeError, match="404"):
            LeverScraper("acme").scrape()


def test_scrape_propagates_request_exceptions():
    with patch(
        "job_hunter.scrapers.lever_scraper.requests.get",
        side_effect=requests.exceptions.ConnectionError("network down"),
    ):
        with pytest.raises(requests.exceptions.ConnectionError):
            LeverScraper("acme").scrape()
