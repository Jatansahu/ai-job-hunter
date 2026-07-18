from job_hunter.scrapers.dummy_scraper import DummyScraper
from job_hunter.tracker.csv_tracker import CSVTracker


def main():
    tracker = CSVTracker()
    scraper = DummyScraper()

    jobs = scraper.scrape()

    added = 0

    for job in jobs:
        if tracker.add_job(job):
            added += 1

    print(f"Found: {len(jobs)} jobs")
    print(f"Added: {added} new jobs")


if __name__ == "__main__":
    main()
