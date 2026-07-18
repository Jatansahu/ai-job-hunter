from dataclasses import dataclass, asdict, field, fields
from datetime import datetime
from typing import Optional


@dataclass
class Job:
    company: str
    title: str
    location: str
    experience: str
    posted_at: str
    apply_url: str
    source: str
    status: str = "New"
    notes: str = ""
    last_checked: str = field(
            default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    description: str = ""
    salary: Optional[str] = None
    employment_type: Optional[str] = None
    skills: str = ""
    match_score: float = 0.0

    created_at: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Job":
        """Reconstruct a Job from a CSV row (all values arrive as strings)."""
        field_names = {f.name for f in fields(cls)}
        kwargs = {key: value for key, value in data.items() if key in field_names}
        kwargs["match_score"] = float(kwargs.get("match_score") or 0.0)
        return cls(**kwargs)
