import re

from job_hunter.config.config import Config
from job_hunter.models.job import Job


class JobFilter:
    """Filters jobs based on user preferences."""

    def __init__(self):
        self.config = Config()

    def is_relevant(self, job: Job) -> bool:
        """Returns True if the job matches the configured criteria."""

        if not self._title_matches(job.title):
            return False

        if not self._location_matches(job.location):
            return False

        if not self._experience_matches(job.experience):
            return False

        return True

    def _title_matches(self, title: str) -> bool:
        title = title.lower()

        return any(keyword.lower() in title for keyword in self.config.keywords)

    def _location_matches(self, location: str) -> bool:
        location = location.lower()

        return any(loc.lower() in location for loc in self.config.locations)

    def _experience_matches(self, experience: str) -> bool:
        if not experience:
            return True

        numbers = re.findall(r"\d+", experience)

        if not numbers:
            return True

        return min(map(int, numbers)) <= self.config.max_experience
