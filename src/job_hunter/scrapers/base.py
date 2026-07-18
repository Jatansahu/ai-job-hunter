from abc import ABC, abstractmethod
from typing import List

from job_hunter.models.job import Job


class BaseScraper(ABC):
    """Base class for all job scrapers."""

    def __init__(self, source: str):
        self.source = source

    @abstractmethod
    def scrape(self) -> List[Job]:
        """
        Scrape jobs from the source.

        Returns:
            List[Job]
        """
        pass
