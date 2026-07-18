from pathlib import Path

import pytest

from job_hunter.models.job import Job
from job_hunter.tracker.csv_tracker import CSVTracker


def make_job(apply_url: str = "https://example.com/job1", **overrides) -> Job:
    defaults = dict(
        company="Acme",
        title="Data Engineer",
        location="Bangalore",
        experience="2 Years",
        posted_at="2026-01-01",
        apply_url=apply_url,
        source="Greenhouse",
    )
    defaults.update(overrides)
    return Job(**defaults)


@pytest.fixture
def tracker(tmp_path: Path) -> CSVTracker:
    return CSVTracker(file_path=str(tmp_path / "jobs.csv"))


def test_creates_csv_with_header_on_init(tracker: CSVTracker):
    assert tracker.file_path.exists()
    assert tracker.get_all_jobs() == []


def test_add_job_adds_new_job(tracker: CSVTracker):
    job = make_job()

    added = tracker.add_job(job)

    assert added is True
    assert tracker.job_exists(job.apply_url) is True
    assert len(tracker.get_all_jobs()) == 1


def test_add_job_rejects_duplicate_apply_url(tracker: CSVTracker):
    job = make_job()
    tracker.add_job(job)

    added_again = tracker.add_job(make_job(title="Different Title"))

    assert added_again is False
    assert len(tracker.get_all_jobs()) == 1


def test_job_exists_false_for_unknown_url(tracker: CSVTracker):
    assert tracker.job_exists("https://example.com/does-not-exist") is False


def test_update_status_changes_status(tracker: CSVTracker):
    job = make_job()
    tracker.add_job(job)

    tracker.update_status(job.apply_url, "Applied")

    rows = tracker.get_all_jobs()
    assert rows[0]["status"] == "Applied"


def test_update_notes_changes_notes(tracker: CSVTracker):
    job = make_job()
    tracker.add_job(job)

    tracker.update_notes(job.apply_url, "Referred by a friend")

    rows = tracker.get_all_jobs()
    assert rows[0]["notes"] == "Referred by a friend"


def test_update_job_replaces_existing_row(tracker: CSVTracker):
    job = make_job()
    tracker.add_job(job)

    updated = make_job(title="Senior Data Engineer")
    result = tracker.update_job(updated)

    assert result is True
    rows = tracker.get_all_jobs()
    assert len(rows) == 1
    assert rows[0]["title"] == "Senior Data Engineer"


def test_update_job_returns_false_when_not_found(tracker: CSVTracker):
    result = tracker.update_job(make_job(apply_url="https://example.com/missing"))

    assert result is False


def test_summary_counts_statuses(tracker: CSVTracker):
    tracker.add_job(make_job(apply_url="https://example.com/1"))
    tracker.add_job(make_job(apply_url="https://example.com/2"))
    tracker.add_job(make_job(apply_url="https://example.com/3"))

    tracker.update_status("https://example.com/1", "Applied")
    tracker.update_status("https://example.com/2", "Interview")
    tracker.update_status("https://example.com/3", "Rejected")

    summary = tracker.summary()

    assert summary == {
        "total": 3,
        "applied": 1,
        "interview": 1,
        "rejected": 1,
    }
