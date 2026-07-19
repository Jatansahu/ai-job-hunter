from typing import Optional

from job_hunter.config.config import Config
from job_hunter.models.job import Job
from job_hunter.utils.dates import hours_since
from job_hunter.utils.experience import parse_min_experience


class JobFilter:
    """Filters jobs based on user preferences."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()

    def is_relevant(self, job: Job) -> bool:
        """Returns True if the job matches the configured criteria."""

        if not self._title_matches(job.title):
            return False

        if not self._location_matches(job.location):
            return False

        if not self._experience_matches(job.experience):
            return False

        if not self._freshness_matches(job.posted_at):
            return False

        return True

    def _title_matches(self, title: str) -> bool:
        title = title.lower()

        return any(keyword.lower() in title for keyword in self.config.keywords)

    def _location_matches(self, location: str) -> bool:
        location = location.lower()

        return any(loc.lower() in location for loc in self.config.locations)

    def _experience_matches(self, experience: str) -> bool:
        min_years = parse_min_experience(experience)

        if min_years is None:
            return True

        return min_years <= self.config.max_experience

    def _freshness_matches(self, posted_at: str) -> bool:
        max_hours = self.config.max_freshness_hours

        if not max_hours:
            return True

        hours = hours_since(posted_at)
        if hours is None:
            # Can't confirm how old the posting is, so it can't pass a freshness check.
            return False

        return hours <= max_hours
