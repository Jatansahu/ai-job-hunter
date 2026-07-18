from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List

from docx import Document
from jinja2 import Environment, FileSystemLoader, select_autoescape
from loguru import logger

from job_hunter.models.job import Job
from job_hunter.models.resume_profile import ResumeProfile
from job_hunter.services.skill_matching import mark_matching_skills
from job_hunter.utils.filenames import sanitize_filename

SUPPORTED_FORMATS = ("markdown", "docx")


class ResumeGenerator:
    """Generates a job-tailored resume from a candidate profile and a Job."""

    def __init__(
        self,
        profile_path: Path = Path("resume/profile.yaml"),
        template_dir: Path = Path("resume/templates"),
        output_dir: Path = Path("reports/resumes"),
    ):
        self.profile_path = Path(profile_path)
        self.template_dir = Path(template_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.profile = ResumeProfile.from_yaml(self.profile_path)

        self._jinja_env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(disabled_extensions=("j2",)),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def generate(
        self,
        job: Job,
        formats: Iterable[str] = SUPPORTED_FORMATS,
    ) -> Dict[str, Path]:
        """Generate a tailored resume for the given job.

        Args:
            job: The job to tailor the resume for.
            formats: Which formats to generate. Subset of ("markdown", "docx").

        Returns:
            A mapping of format name to the generated file path.

        Raises:
            ValueError: If an unsupported format is requested.
        """
        formats = list(formats)
        unsupported = [f for f in formats if f not in SUPPORTED_FORMATS]
        if unsupported:
            raise ValueError(f"Unsupported resume format(s): {unsupported}")

        tailored_summary = self._build_tailored_summary(job)
        skill_groups = mark_matching_skills(self.profile.skill_groups, job.skills)
        base_filename = self._build_base_filename(job)

        generated: Dict[str, Path] = {}

        if "markdown" in formats:
            path = self._render_markdown(job, tailored_summary, skill_groups, base_filename)
            generated["markdown"] = path
            logger.info("Generated Markdown resume: {}", path)

        if "docx" in formats:
            path = self._render_docx(job, tailored_summary, skill_groups, base_filename)
            generated["docx"] = path
            logger.info("Generated DOCX resume: {}", path)

        return generated

    def _build_tailored_summary(self, job: Job) -> str:
        base_summary = self.profile.summary.strip()
        return f"{base_summary} Currently targeting the {job.title} role at {job.company}."

    def _build_base_filename(self, job: Job) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        company = sanitize_filename(job.company)
        title = sanitize_filename(job.title)
        return f"{company}_{title}_{timestamp}"

    def _render_markdown(
        self,
        job: Job,
        tailored_summary: str,
        skill_groups: List[dict],
        base_filename: str,
    ) -> Path:
        template = self._jinja_env.get_template("resume_template.md.j2")
        content = template.render(
            profile=self.profile,
            job=job,
            tailored_summary=tailored_summary,
            skill_groups=skill_groups,
        )

        output_path = self.output_dir / f"{base_filename}.md"
        output_path.write_text(content, encoding="utf-8")
        return output_path

    def _render_docx(
        self,
        job: Job,
        tailored_summary: str,
        skill_groups: List[dict],
        base_filename: str,
    ) -> Path:
        document = Document()

        document.add_heading(self.profile.full_name, level=0)
        document.add_paragraph(
            f"{self.profile.email} | {self.profile.phone} | {self.profile.location}"
        )
        document.add_paragraph(
            f"{self.profile.linkedin} | {self.profile.github} | {self.profile.portfolio}"
        )

        document.add_heading("Summary", level=1)
        document.add_paragraph(tailored_summary)

        document.add_heading("Work Experience", level=1)
        for entry in self.profile.experience:
            document.add_heading(f"{entry.title} | {entry.company} — {entry.location}", level=2)
            document.add_paragraph(f"{entry.start_date} – {entry.end_date}")

            for section in entry.subsections:
                if section.heading:
                    heading_paragraph = document.add_paragraph()
                    heading_paragraph.add_run(section.heading).italic = True

                for bullet in section.bullets:
                    document.add_paragraph(bullet, style="List Bullet")

            if entry.tech_stack:
                tech_paragraph = document.add_paragraph()
                tech_paragraph.add_run("Tech: ").bold = True
                tech_paragraph.add_run(entry.tech_stack)

        document.add_heading("Education", level=1)
        for entry in self.profile.education:
            edu_paragraph = document.add_paragraph()
            edu_paragraph.add_run(entry.institution).bold = True
            edu_paragraph.add_run(f" — {entry.degree} ({entry.graduation_date})")
            if entry.coursework:
                document.add_paragraph(f"Relevant coursework: {entry.coursework}")

        document.add_heading("Skills", level=1)
        for group in skill_groups:
            skills_paragraph = document.add_paragraph()
            skills_paragraph.add_run(f"{group['category']}: ").bold = True
            for i, item in enumerate(group["items"]):
                run = skills_paragraph.add_run(item["name"])
                run.bold = item["matched"]
                if i < len(group["items"]) - 1:
                    skills_paragraph.add_run(", ")

        if self.profile.achievements:
            document.add_heading("Achievements & Involvement", level=1)
            for achievement in self.profile.achievements:
                document.add_paragraph(achievement, style="List Bullet")

        if self.profile.certifications:
            document.add_heading("Certifications", level=1)
            for cert in self.profile.certifications:
                document.add_paragraph(cert, style="List Bullet")

        output_path = self.output_dir / f"{base_filename}.docx"
        document.save(str(output_path))
        return output_path
