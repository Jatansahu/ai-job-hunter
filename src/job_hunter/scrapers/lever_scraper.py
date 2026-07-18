from typing import List

import requests

from job_hunter.models.job import Job
from job_hunter.scrapers.base import BaseScraper


class LeverScraper(BaseScraper):
    def __init__(self, company: str):
        super().__init__("Lever")
        self.company = company
        self.url = f"https://api.lever.co/v0/postings/{company}?mode=json"

    def scrape(self) -> List[Job]:
        """Scrape open jobs for this company from the Lever API.

        Returns:
            List[Job]

        Raises:
            RuntimeError: If the API responds with a non-200 status code.
            requests.RequestException: If the request itself fails (network error, timeout, ...).
        """
        response = requests.get(self.url, timeout=30)

        if response.status_code != 200:
            raise RuntimeError(
                f"Lever API returned HTTP {response.status_code} for '{self.company}'"
            )

        data = response.json()

        return [
            Job(
                company=self.company.title(),
                title=item.get("text", ""),
                location=item.get("categories", {}).get("location", ""),
                experience="Not Specified",
                posted_at="",
                apply_url=item.get("hostedUrl", ""),
                source="Lever",
            )
            for item in data
        ]
