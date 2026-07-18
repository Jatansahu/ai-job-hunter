from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import yaml


@dataclass
class SkillGroup:
    """A labeled category of skills, e.g. 'Languages' -> ['Python', 'SQL']."""

    category: str
    items: List[str] = field(default_factory=list)


@dataclass
class ExperienceSubsection:
    """An optional named grouping of bullets within a single role.

    Some roles report bullets under sub-headings (e.g. "Data Platform",
    "Operations"). Roles without sub-headings use a single subsection with
    heading=None.
    """

    heading: Optional[str]
    bullets: List[str] = field(default_factory=list)


@dataclass
class ExperienceEntry:
    """A single work experience entry in a resume."""

    title: str
    company: str
    location: str
    start_date: str
    end_date: str
    subsections: List[ExperienceSubsection] = field(default_factory=list)
    tech_stack: str = ""

    def all_bullets(self) -> List[str]:
        return [bullet for section in self.subsections for bullet in section.bullets]


@dataclass
class EducationEntry:
    """A single education entry in a resume."""

    degree: str
    institution: str
    location: str
    graduation_date: str
    coursework: str = ""


@dataclass
class ResumeProfile:
    """Full resume content for a candidate, independent of any job matching criteria."""

    full_name: str
    email: str
    phone: str
    location: str
    linkedin: str
    github: str
    portfolio: str
    summary: str
    skill_groups: List[SkillGroup]
    experience: List[ExperienceEntry]
    education: List[EducationEntry]
    achievements: List[str] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)

    def all_skills(self) -> List[str]:
        """Flattened list of every skill across all categories."""
        return [item for group in self.skill_groups for item in group.items]

    @classmethod
    def from_yaml(cls, profile_path: Path) -> "ResumeProfile":
        """Load a ResumeProfile from a YAML file.

        Args:
            profile_path: Path to the resume profile YAML file.

        Returns:
            A populated ResumeProfile instance.

        Raises:
            FileNotFoundError: If the profile file does not exist.
        """
        if not profile_path.exists():
            raise FileNotFoundError(f"Resume profile not found: {profile_path}")

        with open(profile_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        contact = data.get("contact", {})

        skill_groups = [
            SkillGroup(category=group["category"], items=group.get("items", []))
            for group in data.get("skill_groups", [])
        ]

        experience = [
            ExperienceEntry(
                title=entry["title"],
                company=entry["company"],
                location=entry.get("location", ""),
                start_date=entry.get("start_date", ""),
                end_date=entry.get("end_date", "Present"),
                subsections=[
                    ExperienceSubsection(
                        heading=section.get("heading"),
                        bullets=section.get("bullets", []),
                    )
                    for section in entry.get("subsections", [])
                ],
                tech_stack=entry.get("tech_stack", ""),
            )
            for entry in data.get("experience", [])
        ]

        education = [
            EducationEntry(
                degree=entry["degree"],
                institution=entry["institution"],
                location=entry.get("location", ""),
                graduation_date=entry.get("graduation_date", ""),
                coursework=entry.get("coursework", ""),
            )
            for entry in data.get("education", [])
        ]

        return cls(
            full_name=data.get("full_name", ""),
            email=contact.get("email", ""),
            phone=contact.get("phone", ""),
            location=contact.get("location", ""),
            linkedin=contact.get("linkedin", ""),
            github=contact.get("github", ""),
            portfolio=contact.get("portfolio", ""),
            summary=data.get("summary", ""),
            skill_groups=skill_groups,
            experience=experience,
            education=education,
            achievements=data.get("achievements", []),
            certifications=data.get("certifications", []),
        )
