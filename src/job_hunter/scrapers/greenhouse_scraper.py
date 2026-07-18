import requests
from bs4 import BeautifulSoup

from job_hunter.models.job import Job
from job_hunter.scrapers.base import BaseScraper


class GreenhouseScraper(BaseScraper):
    def __init__(self, company: str):
        super().__init__("Greenhouse")
        self.company = company
        self.url = f"https://boards.greenhouse.io/{company}"

    def scrape(self):
        jobs = []

        response = requests.get(
            self.url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 Chrome/124 Safari/537.36"
                )
            },
            timeout=30,
        )

        if response.status_code != 200:
            print(f"Failed to fetch {self.company}")
            return jobs

        soup = BeautifulSoup(response.text, "lxml")

        for job in soup.select("div.opening"):
            title = job.select_one("a").text.strip()
            link = "https://boards.greenhouse.io" + job.select_one("a")["href"]

            location = "Remote"

            loc = job.select_one(".location")

            if loc:
                location = loc.text.strip()

            jobs.append(
                Job(
                    company=self.company.title(),
                    title=title,
                    location=location,
                    experience="Not Specified",
                    posted_at="",
                    apply_url=link,
                    source="Greenhouse",
                )
            )

        return jobs
