from datetime import datetime, timedelta, timezone

from job_hunter.utils.dates import hours_since, parse_posted_at


def test_parse_posted_at_handles_timezone_offset():
    parsed = parse_posted_at("2026-06-02T08:58:57-04:00")

    assert parsed is not None
    assert parsed.tzinfo is not None


def test_parse_posted_at_handles_utc_z_suffix():
    parsed = parse_posted_at("2026-06-02T12:58:57Z")

    assert parsed is not None


def test_parse_posted_at_returns_none_for_empty_or_invalid():
    assert parse_posted_at("") is None
    assert parse_posted_at("not-a-date") is None


def test_hours_since_recent_timestamp_is_small():
    recent = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()

    hours = hours_since(recent)

    assert hours is not None
    assert 1.9 < hours < 2.1


def test_hours_since_returns_none_when_unparseable():
    assert hours_since("") is None
