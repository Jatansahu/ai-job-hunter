from job_hunter.scrapers.greenhouse_scraper import GreenhouseScraper
from job_hunter.tracker.csv_tracker import CSVTracker


def main():
    tracker = CSVTracker()

    scraper = GreenhouseScraper("stripe")

    jobs = scraper.scrape()

    print(f"Found {len(jobs)} jobs")

    added = 0

    for job in jobs:
        if tracker.add_job(job):
            added += 1

    print(f"Added {added} jobs")


if __name__ == "__main__":
    main()
