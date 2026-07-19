from typing import List

import requests

from job_hunter.models.job import Job
from job_hunter.scrapers.base import BaseScraper
from job_hunter.utils.experience import extract_experience_from_text
from job_hunter.utils.html_text import strip_html


class GreenhouseScraper(BaseScraper):

    def __init__(self, company: str):
        super().__init__("Greenhouse")
        self.company = company
        self.url = (
            f"https://boards-api.greenhouse.io/v1/boards/"
            f"{company}/jobs?content=true"
        )

    def scrape(self) -> List[Job]:
        """Scrape open jobs for this company from the Greenhouse API.

        Requests full job description content so experience requirements can
        be parsed from the posting text rather than left unspecified.

        Returns:
            List[Job]

        Raises:
            RuntimeError: If the API responds with a non-200 status code.
            requests.RequestException: If the request itself fails (network error, timeout, ...).
        """
        response = requests.get(self.url, timeout=30)

        if response.status_code != 200:
            raise RuntimeError(
                f"Greenhouse API returned HTTP {response.status_code} for '{self.company}'"
            )

        data = response.json()

        return [self._to_job(item) for item in data.get("jobs", [])]

    def _to_job(self, item: dict) -> Job:
        description = strip_html(item.get("content", ""))

        return Job(
            company=self.company.title(),
            title=item["title"],
            location=item["location"]["name"],
            experience=extract_experience_from_text(description),
            posted_at=item.get("first_published") or item["updated_at"],
            apply_url=item["absolute_url"],
            source="Greenhouse",
            description=description,
        )
