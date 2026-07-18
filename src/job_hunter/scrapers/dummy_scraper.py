from job_hunter.models.job import Job
from job_hunter.scrapers.base import BaseScraper


class DummyScraper(BaseScraper):
    def __init__(self):
        super().__init__("Dummy")

    def scrape(self):
        return [
            Job(
                company="Google",
                title="Data Engineer",
                location="Bangalore",
                experience="1-3 Years",
                posted_at="Today",
                apply_url="https://example.com/job1",
                source=self.source,
                description="Dummy job for testing",
                skills="Python, SQL, AWS",
            ),
            Job(
                company="Microsoft",
                title="Data Engineer",
                location="Hyderabad",
                experience="2 Years",
                posted_at="Today",
                apply_url="https://example.com/job2",
                source=self.source,
                description="Another dummy job",
                skills="Python, Spark, Azure",
            ),
        ]
