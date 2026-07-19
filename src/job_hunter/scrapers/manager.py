from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, List, Optional

from loguru import logger

from job_hunter.config.config import Config
from job_hunter.models.job import Job
from job_hunter.scrapers.greenhouse_scraper import GreenhouseScraper
from job_hunter.scrapers.lever_scraper import LeverScraper
from job_hunter.utils.dates import parse_posted_at

_EPOCH = datetime.min.replace(tzinfo=timezone.utc)

DEFAULT_MAX_WORKERS = 8
DEFAULT_MAX_RETRIES = 2


@dataclass
class ScrapeTask:
    """A single company scrape to run, decoupled from which scraper class produced it."""

    source: str
    company: str
    scrape: Callable[[], List[Job]]


class ScraperManager:
    """Coordinates scraping across all configured sources, in parallel."""

    def __init__(
        self,
        config: Optional[Config] = None,
        max_workers: int = DEFAULT_MAX_WORKERS,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ):
        self.config = config or Config()
        self.max_workers = max_workers
        self.max_retries = max_retries

    def scrape_all(self) -> List[Job]:
        """Scrape every configured company concurrently and aggregate the results.

        A company whose scrape fails after all retry attempts is logged and
        skipped; it does not prevent other companies from being scraped.

        Returns:
            List[Job] aggregated across all sources.
        """
        tasks = self._build_tasks()
        jobs: List[Job] = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_task = {
                executor.submit(self._scrape_with_retry, task): task for task in tasks
            }

            for future in as_completed(future_to_task):
                task = future_to_task[future]

                try:
                    result = future.result()
                except Exception as exc:
                    logger.error(
                        "{} -> {}: giving up after {} attempt(s): {}",
                        task.source,
                        task.company,
                        self.max_retries + 1,
                        exc,
                    )
                    continue

                capped_result = self._apply_company_cap(result)
                logger.info(
                    "{} -> {}: scraped {} job(s) ({} kept after cap)",
                    task.source, task.company, len(result), len(capped_result),
                )
                jobs.extend(capped_result)

        return jobs

    def _apply_company_cap(self, jobs: List[Job]) -> List[Job]:
        """Keep only the most recently posted `max_jobs_per_company` jobs, if configured."""
        cap = self.config.max_jobs_per_company
        if not cap or len(jobs) <= cap:
            return jobs

        def posted_at_key(job: Job) -> datetime:
            return parse_posted_at(job.posted_at) or _EPOCH

        return sorted(jobs, key=posted_at_key, reverse=True)[:cap]

    def _build_tasks(self) -> List[ScrapeTask]:
        greenhouse_tasks = [
            ScrapeTask(source="Greenhouse", company=company, scrape=GreenhouseScraper(company).scrape)
            for company in self.config.greenhouse_companies
        ]
        lever_tasks = [
            ScrapeTask(source="Lever", company=company, scrape=LeverScraper(company).scrape)
            for company in self.config.lever_companies
        ]
        return greenhouse_tasks + lever_tasks

    def _scrape_with_retry(self, task: ScrapeTask) -> List[Job]:
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 2):
            try:
                return task.scrape()
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "{} -> {}: attempt {}/{} failed: {}",
                    task.source,
                    task.company,
                    attempt,
                    self.max_retries + 1,
                    exc,
                )

        raise last_error
