from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from jinja2 import Environment, FileSystemLoader, select_autoescape
from loguru import logger
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from job_hunter.models.job import Job
from job_hunter.models.resume_profile import ResumeProfile
from job_hunter.services.pdf_fonts import PDF_FONT_BOLD, PDF_FONT_REGULAR, register_pdf_fonts
from job_hunter.services.skill_matching import top_matched_skill_names
from job_hunter.utils.filenames import sanitize_filename

SUPPORTED_FORMATS = ("markdown", "docx", "pdf")
PDF_MARGIN = 0.75 * inch


class CoverLetterGenerator:
    """Generates a job-tailored cover letter from a candidate profile and a Job."""

    def __init__(
        self,
        profile_path: Path = Path("resume/profile.yaml"),
        template_dir: Path = Path("resume/templates"),
        output_dir: Path = Path("reports/cover_letters"),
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
        """Generate a tailored cover letter for the given job.

        Args:
            job: The job to tailor the cover letter for.
            formats: Which formats to generate. Subset of ("markdown", "docx").

        Returns:
            A mapping of format name to the generated file path.

        Raises:
            ValueError: If an unsupported format is requested.
        """
        formats = list(formats)
        unsupported = [f for f in formats if f not in SUPPORTED_FORMATS]
        if unsupported:
            raise ValueError(f"Unsupported cover letter format(s): {unsupported}")

        context = self._build_context(job)
        base_filename = self._build_base_filename(job)

        generated: Dict[str, Path] = {}

        if "markdown" in formats:
            path = self._render_markdown(context, base_filename)
            generated["markdown"] = path
            logger.info("Generated Markdown cover letter: {}", path)

        if "docx" in formats:
            path = self._render_docx(context, base_filename)
            generated["docx"] = path
            logger.info("Generated DOCX cover letter: {}", path)

        if "pdf" in formats:
            path = self._render_pdf(context, base_filename)
            generated["pdf"] = path
            logger.info("Generated PDF cover letter: {}", path)

        return generated

    def _build_context(self, job: Job) -> dict:
        top_skills = top_matched_skill_names(self.profile.skill_groups, job.skills, limit=3)
        if not top_skills:
            top_skills = self.profile.all_skills()[:3]

        latest_role = self.profile.experience[0] if self.profile.experience else None

        opening_paragraph = (
            f"I am writing to express my interest in the {job.title} position at "
            f"{job.company}. {self.profile.summary.strip()}"
        )

        if latest_role:
            body_paragraph = (
                f"In my current role as {latest_role.title} at {latest_role.company}, "
                f"I have worked extensively with {', '.join(top_skills)}, which aligns "
                f"directly with what {job.company} is looking for in this role."
            )
        else:
            body_paragraph = (
                f"My experience with {', '.join(top_skills)} aligns directly with what "
                f"{job.company} is looking for in this role."
            )

        closing_paragraph = (
            f"I would welcome the opportunity to discuss how my background in data "
            f"engineering can contribute to {job.company}'s team. Thank you for your "
            f"time and consideration."
        )

        return {
            "profile": self.profile,
            "job": job,
            "today_date": datetime.now().strftime("%B %d, %Y"),
            "salutation": f"Dear {job.company} Hiring Team,",
            "opening_paragraph": opening_paragraph,
            "body_paragraph": body_paragraph,
            "closing_paragraph": closing_paragraph,
        }

    def _build_base_filename(self, job: Job) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        company = sanitize_filename(job.company)
        title = sanitize_filename(job.title)
        return f"{company}_{title}_cover_letter_{timestamp}"

    def _render_markdown(self, context: dict, base_filename: str) -> Path:
        template = self._jinja_env.get_template("cover_letter_template.md.j2")
        content = template.render(**context)

        output_path = self.output_dir / f"{base_filename}.md"
        output_path.write_text(content, encoding="utf-8")
        return output_path

    def _render_docx(self, context: dict, base_filename: str) -> Path:
        profile: ResumeProfile = context["profile"]
        document = Document()

        document.add_paragraph(profile.full_name)
        document.add_paragraph(f"{profile.email} | {profile.phone} | {profile.location}")
        document.add_paragraph(f"{profile.linkedin} | {profile.github} | {profile.portfolio}")
        document.add_paragraph("")
        document.add_paragraph(context["today_date"])
        document.add_paragraph("")
        document.add_paragraph(context["salutation"])
        document.add_paragraph("")
        document.add_paragraph(context["opening_paragraph"])
        document.add_paragraph("")
        document.add_paragraph(context["body_paragraph"])
        document.add_paragraph("")
        document.add_paragraph(context["closing_paragraph"])
        document.add_paragraph("")
        document.add_paragraph("Sincerely,")
        document.add_paragraph(profile.full_name)

        output_path = self.output_dir / f"{base_filename}.docx"
        document.save(str(output_path))
        return output_path

    def _render_pdf(self, context: dict, base_filename: str) -> Path:
        register_pdf_fonts()
        profile: ResumeProfile = context["profile"]

        body_style = ParagraphStyle("body", fontName=PDF_FONT_REGULAR, fontSize=10.5, leading=14, spaceAfter=10)
        header_style = ParagraphStyle("header", fontName=PDF_FONT_BOLD, fontSize=11, leading=14, spaceAfter=2)

        def esc(text: str) -> str:
            return xml_escape(text)

        story = [
            Paragraph(esc(profile.full_name), header_style),
            Paragraph(esc(f"{profile.email} | {profile.phone} | {profile.location}"), body_style),
            Paragraph(esc(f"{profile.linkedin} | {profile.github} | {profile.portfolio}"), body_style),
            Spacer(1, 12),
            Paragraph(esc(context["today_date"]), body_style),
            Spacer(1, 12),
            Paragraph(esc(context["salutation"]), body_style),
            Paragraph(esc(context["opening_paragraph"]), body_style),
            Paragraph(esc(context["body_paragraph"]), body_style),
            Paragraph(esc(context["closing_paragraph"]), body_style),
            Paragraph("Sincerely,", body_style),
            Paragraph(esc(profile.full_name), body_style),
        ]

        output_path = self.output_dir / f"{base_filename}.pdf"
        doc = SimpleDocTemplate(
            str(output_path), pagesize=LETTER,
            topMargin=PDF_MARGIN, bottomMargin=PDF_MARGIN, leftMargin=PDF_MARGIN, rightMargin=PDF_MARGIN,
        )
        doc.build(story)
        return output_path
