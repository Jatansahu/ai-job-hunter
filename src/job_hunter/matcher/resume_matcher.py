from pathlib import Path
from typing import List, Optional, Tuple

import yaml

from job_hunter.models.job import Job
from job_hunter.models.resume_match_result import ResumeMatchResult
from job_hunter.services.skill_matching import parse_job_skills
from job_hunter.utils.experience import parse_min_experience

TITLE_WEIGHT = 25.0
SKILL_WEIGHT = 40.0
LOCATION_WEIGHT = 15.0
EXPERIENCE_WEIGHT = 20.0

PARTIAL_EXPERIENCE_CREDIT = 0.5
EXPERIENCE_TOLERANCE_YEARS = 1


class ResumeMatcher:
    """Scores how well a job matches the candidate's resume criteria."""

    def __init__(self, config_path: Path = Path("config/resume.yaml")):
        self.config_path = Path(config_path)

        if not self.config_path.exists():
            raise FileNotFoundError(f"Resume config not found: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            self.resume = yaml.safe_load(f) or {}

    def match(self, job: Job) -> ResumeMatchResult:
        """Score a job against the candidate's resume criteria.

        Args:
            job: The job to score.

        Returns:
            A ResumeMatchResult with the weighted score and its breakdown.
        """
        title_score, matched_title = self._title_score(job.title)
        skill_score, matched_skills, missing_skills = self._skill_score(job)
        location_score, matched_location = self._location_score(job.location)
        experience_score, experience_note = self._experience_score(job.experience)

        total = round(
            min(title_score + skill_score + location_score + experience_score, 100),
            2,
        )

        reasoning = self._build_reasoning(
            matched_title=matched_title,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            job_skill_count=len(parse_job_skills(job.skills)),
            matched_location=matched_location,
            experience_note=experience_note,
        )

        return ResumeMatchResult(
            score=total,
            title_score=title_score,
            skill_score=skill_score,
            location_score=location_score,
            experience_score=experience_score,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            reasoning=reasoning,
        )

    def _title_score(self, title: str) -> Tuple[float, Optional[str]]:
        title_lower = title.lower()

        for preferred_title in self.resume.get("preferred_titles", []):
            if preferred_title.lower() in title_lower:
                return TITLE_WEIGHT, preferred_title

        return 0.0, None

    def _skill_score(self, job: Job) -> Tuple[float, List[str], List[str]]:
        job_skills = parse_job_skills(job.skills)
        if not job_skills:
            return 0.0, [], []

        job_skill_original_case = {
            s.strip().lower(): s.strip() for s in job.skills.split(",") if s.strip()
        }
        resume_skill_by_lower = {s.lower(): s for s in self.resume.get("skills", [])}

        matched_skills = [
            resume_skill_by_lower[js] for js in sorted(job_skills) if js in resume_skill_by_lower
        ]
        missing_skills = [
            job_skill_original_case[js] for js in sorted(job_skills) if js not in resume_skill_by_lower
        ]

        coverage = len(matched_skills) / len(job_skills)
        return round(SKILL_WEIGHT * coverage, 2), matched_skills, missing_skills

    def _location_score(self, location: str) -> Tuple[float, Optional[str]]:
        location_lower = location.lower()

        for preferred_location in self.resume.get("preferred_locations", []):
            if preferred_location.lower() in location_lower:
                return LOCATION_WEIGHT, preferred_location

        return 0.0, None

    def _experience_score(self, experience: str) -> Tuple[float, str]:
        candidate_years = self.resume.get("experience", 0)
        required_years = parse_min_experience(experience)

        if required_years is None:
            return EXPERIENCE_WEIGHT, "Experience requirement not specified by the job."

        if candidate_years >= required_years:
            return (
                EXPERIENCE_WEIGHT,
                f"Candidate's {candidate_years} years meets the {required_years}-year requirement.",
            )

        if candidate_years >= required_years - EXPERIENCE_TOLERANCE_YEARS:
            return (
                round(EXPERIENCE_WEIGHT * PARTIAL_EXPERIENCE_CREDIT, 2),
                f"Candidate's {candidate_years} years is close to the {required_years}-year requirement.",
            )

        return (
            0.0,
            f"Candidate's {candidate_years} years falls short of the {required_years}-year requirement.",
        )

    def _build_reasoning(
        self,
        matched_title: Optional[str],
        matched_skills: List[str],
        missing_skills: List[str],
        job_skill_count: int,
        matched_location: Optional[str],
        experience_note: str,
    ) -> str:
        parts = []

        if matched_title:
            parts.append(f"Title matches preferred title '{matched_title}'.")
        else:
            parts.append("Title does not match any preferred title.")

        if job_skill_count:
            parts.append(
                f"Matched {len(matched_skills)}/{job_skill_count} required skills"
                + (f" ({', '.join(matched_skills)})." if matched_skills else ".")
            )
            if missing_skills:
                parts.append(f"Missing skills: {', '.join(missing_skills)}.")
        else:
            parts.append("Job posting did not list any skills to match against.")

        if matched_location:
            parts.append(f"Location matches preferred location '{matched_location}'.")
        else:
            parts.append("Location does not match any preferred location.")

        parts.append(experience_note)

        return " ".join(parts)
