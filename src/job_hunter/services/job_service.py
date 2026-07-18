import time

from loguru import logger

from job_hunter.matcher.job_filter import JobFilter
from job_hunter.matcher.resume_matcher import ResumeMatcher
from job_hunter.scrapers.manager import ScraperManager
from job_hunter.tracker.csv_tracker import CSVTracker


class JobService:
    """Coordinates scraping, filtering, and storing jobs."""

    def __init__(self):
        self.scraper_manager = ScraperManager()
        self.job_filter = JobFilter()
        self.tracker = CSVTracker()
        self.resume_matcher = ResumeMatcher()

    def run(self):
        start_time = time.perf_counter()

        try:
            jobs = self.scraper_manager.scrape_all()
        except Exception:
            logger.exception("Job scraping run failed")
            raise

        total_jobs = len(jobs)
        new_jobs = 0

        scored_jobs = [(job, self.resume_matcher.match(job)) for job in jobs]
        scored_jobs.sort(key=lambda pair: pair[1].score, reverse=True)

        for job, match_result in scored_jobs:
            if not self.job_filter.is_relevant(job):
                continue

            job.match_score = match_result.score

            if self.tracker.job_exists(job.apply_url):
                self.tracker.update_job(job)
            else:
                self.tracker.add_job(job)
                new_jobs += 1

        summary = self.tracker.summary()
        elapsed_seconds = round(time.perf_counter() - start_time, 2)

        logger.info(
            "Run complete: {} scraped, {} added, {}s elapsed",
            total_jobs,
            new_jobs,
            elapsed_seconds,
        )

        return {
            "scraped": total_jobs,
            "added": new_jobs,
            "tracker": summary,
            "elapsed_seconds": elapsed_seconds,
        }
