from datetime import datetime, timezone
from typing import List

import requests

from job_hunter.models.job import Job
from job_hunter.scrapers.base import BaseScraper
from job_hunter.utils.experience import extract_experience_from_text
from job_hunter.utils.html_text import strip_html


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

        return [self._to_job(item) for item in data]

    def _to_job(self, item: dict) -> Job:
        description = self._build_description(item)

        return Job(
            company=self.company.title(),
            title=item.get("text", ""),
            location=item.get("categories", {}).get("location", ""),
            experience=extract_experience_from_text(description),
            posted_at=self._parse_posted_at(item.get("createdAt")),
            apply_url=item.get("hostedUrl", ""),
            source="Lever",
            description=description,
        )

    @staticmethod
    def _build_description(item: dict) -> str:
        parts = [item.get("descriptionPlain", ""), item.get("additionalPlain", "")]
        parts.extend(strip_html(entry.get("content", "")) for entry in item.get("lists", []))
        return " ".join(part for part in parts if part)

    @staticmethod
    def _parse_posted_at(created_at_ms) -> str:
        if not created_at_ms:
            return ""

        return datetime.fromtimestamp(created_at_ms / 1000, tz=timezone.utc).isoformat()
