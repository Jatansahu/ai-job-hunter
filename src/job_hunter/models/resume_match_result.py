from dataclasses import dataclass, field
from typing import List


@dataclass
class ResumeMatchResult:
    """Detailed outcome of scoring a job against a candidate's resume criteria."""

    score: float
    title_score: float
    skill_score: float
    location_score: float
    experience_score: float
    matched_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    reasoning: str = ""
