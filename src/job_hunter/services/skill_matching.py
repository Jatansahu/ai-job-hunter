import re
from typing import List

from job_hunter.models.resume_profile import SkillGroup


def parse_job_skills(raw_skills: str) -> set:
    """Split a job's comma-separated skills string into a lowercase set."""
    return {s.strip().lower() for s in raw_skills.split(",") if s.strip()}


def skill_matches(item: str, job_skills: set) -> bool:
    """Whether any job skill appears as a whole word inside a profile skill entry."""
    item_lower = item.lower()
    return any(re.search(rf"\b{re.escape(js)}\b", item_lower) for js in job_skills)


def mark_matching_skills(skill_groups: List[SkillGroup], raw_job_skills: str) -> List[dict]:
    """Return skill groups with each item flagged as matched against a job's skills.

    Grouping is preserved (Languages, Cloud & Storage, ...); items matching the
    job's listed skills are flagged so renderers can bold/highlight them.
    """
    job_skills = parse_job_skills(raw_job_skills)

    return [
        {
            "category": group.category,
            "items": [
                {"name": item, "matched": skill_matches(item, job_skills)}
                for item in group.items
            ],
        }
        for group in skill_groups
    ]


def top_matched_skill_names(skill_groups: List[SkillGroup], raw_job_skills: str, limit: int = 3) -> List[str]:
    """Flat list of the first `limit` skill names that matched the job's skills."""
    marked = mark_matching_skills(skill_groups, raw_job_skills)
    matched = [
        item["name"]
        for group in marked
        for item in group["items"]
        if item["matched"]
    ]
    return matched[:limit]
