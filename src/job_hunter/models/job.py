from dataclasses import dataclass, asdict, field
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
