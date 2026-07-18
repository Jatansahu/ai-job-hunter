from job_hunter.models.job import Job
from job_hunter.tracker.csv_tracker import CSVTracker

tracker = CSVTracker()

job = Job(
    company="Google",
    title="Data Engineer",
    location="Bangalore",
    experience="2 Years",
    posted_at="Today",
    apply_url="https://careers.google.com/job123",
    source="Google Careers",
)

tracker.add_job(job)

print(tracker.get_all_jobs())
