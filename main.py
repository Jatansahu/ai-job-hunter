from job_hunter.config.config import Config
from job_hunter.scrapers.greenhouse_scraper import GreenhouseScraper
from job_hunter.tracker.csv_tracker import CSVTracker


def main():
    config = Config()
    tracker = CSVTracker()

    total_jobs = 0
    new_jobs = 0

    for company in config.greenhouse_companies:
        print(f"Scraping {company}...")

        scraper = GreenhouseScraper(company)
        jobs = scraper.scrape()

        total_jobs += len(jobs)

        for job in jobs:
            if tracker.add_job(job):
                new_jobs += 1

    print("\n========== Summary ==========")
    print(f"Total jobs scraped : {total_jobs}")
    print(f"New jobs added     : {new_jobs}")


if __name__ == "__main__":
    main()
