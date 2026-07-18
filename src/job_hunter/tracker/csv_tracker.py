import csv
from pathlib import Path

from job_hunter.models.job import Job


class CSVTracker:
    def __init__(self, file_path: str = "data/jobs.csv"):
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.file_path.exists():
            self._create_csv()

    def _create_csv(self):
        with open(self.file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=Job(
                    company="",
                    title="",
                    location="",
                    experience="",
                    posted_at="",
                    apply_url="",
                    source=""
                ).to_dict().keys(),
            )
            writer.writeheader()

    def get_all_jobs(self):
        with open(self.file_path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def job_exists(self, apply_url: str):
        jobs = self.get_all_jobs()
        return any(job["apply_url"] == apply_url for job in jobs)

    def add_job(self, job: Job):
        if self.job_exists(job.apply_url):
            return False

        with open(self.file_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=job.to_dict().keys())
            writer.writerow(job.to_dict())

        return True

    def update_status(self, apply_url: str, status: str):
        jobs = self.get_all_jobs()

        for job in jobs:
            if job["apply_url"] == apply_url:
                job["status"] = status

        self._write_all(jobs)


    def update_notes(self, apply_url: str, notes: str):
        jobs = self.get_all_jobs()

        for job in jobs:
            if job["apply_url"] == apply_url:
                job["notes"] = notes

        self._write_all(jobs)


    def _write_all(self, jobs):
        if not jobs:
            return

        fieldnames = Job(
            company="",
            title="",
            location="",
            experience="",
            posted_at="",
            apply_url="",
            source="",
        ).to_dict().keys()

        with open(self.file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(jobs)
    
    def summary(self):
        jobs = self.get_all_jobs()

        return {
            "total": len(jobs),
            "applied": sum(job.get("status", "New") == "Applied" for job in jobs),
            "interview": sum(job.get("status", "New") == "Interview" for job in jobs),
            "rejected": sum(job.get("status", "New") == "Rejected" for job in jobs),
        }
        
    def update_job(self, updated_job: Job):
        jobs = self.get_all_jobs()

        updated = False

        for i, job in enumerate(jobs):
            if job["apply_url"] == updated_job.apply_url:
                jobs[i] = updated_job.to_dict()
                updated = True
                break

        if updated:
            self._write_all(jobs)

        return updated
