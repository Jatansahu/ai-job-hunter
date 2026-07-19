from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from docx.shared import Inches, Pt
from jinja2 import Environment, FileSystemLoader, select_autoescape
from loguru import logger
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate

from job_hunter.models.job import Job
from job_hunter.models.resume_profile import ResumeProfile
from job_hunter.services.pdf_fonts import PDF_FONT_BOLD, PDF_FONT_REGULAR, register_pdf_fonts
from job_hunter.services.skill_matching import mark_matching_skills
from job_hunter.utils.filenames import sanitize_filename

SUPPORTED_FORMATS = ("markdown", "docx", "pdf")

# Tuned so the fixed content in resume/profile.yaml renders on a single page.
# If you significantly grow the profile content, these may need adjusting.
COMPACT_MARGIN = Inches(0.35)
BODY_FONT_SIZE = 8.7
HEADING_FONT_SIZE = 10
NAME_FONT_SIZE = 14


class ResumeGenerator:
    """Generates a job-tailored, one-page resume from a candidate profile and a Job."""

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
            formats: Which formats to generate. Subset of ("markdown", "docx", "pdf").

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
            path = self._render_docx(tailored_summary, skill_groups, base_filename)
            generated["docx"] = path
            logger.info("Generated DOCX resume: {}", path)

        if "pdf" in formats:
            path = self._render_pdf(tailored_summary, skill_groups, base_filename)
            generated["pdf"] = path
            logger.info("Generated PDF resume: {}", path)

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

    # -- DOCX -----------------------------------------------------------

    def _render_docx(
        self,
        tailored_summary: str,
        skill_groups: List[dict],
        base_filename: str,
    ) -> Path:
        document = Document()

        style = document.styles["Normal"]
        style.font.size = Pt(BODY_FONT_SIZE)

        section = document.sections[0]
        section.top_margin = COMPACT_MARGIN
        section.bottom_margin = COMPACT_MARGIN
        section.left_margin = COMPACT_MARGIN
        section.right_margin = COMPACT_MARGIN

        name_paragraph = document.add_paragraph()
        name_paragraph.paragraph_format.space_after = Pt(0)
        name_run = name_paragraph.add_run(self.profile.full_name)
        name_run.bold = True
        name_run.font.size = Pt(NAME_FONT_SIZE)

        self._add_tight_paragraph(
            document, f"{self.profile.email} | {self.profile.phone} | {self.profile.location}"
        )
        self._add_tight_paragraph(
            document, f"{self.profile.linkedin} | {self.profile.github} | {self.profile.portfolio}"
        )

        self._add_docx_heading(document, "Summary")
        self._add_tight_paragraph(document, tailored_summary)

        self._add_docx_heading(document, "Work Experience")
        for entry in self.profile.experience:
            self._add_tight_paragraph(
                document, f"{entry.title} | {entry.company} — {entry.location}", bold=True
            )
            self._add_tight_paragraph(document, f"{entry.start_date} – {entry.end_date}")

            for subsection in entry.subsections:
                if subsection.heading:
                    self._add_tight_paragraph(document, subsection.heading, italic=True)
                for bullet in subsection.bullets:
                    self._add_docx_bullet(document, bullet)

            if entry.tech_stack:
                tech_paragraph = self._add_tight_paragraph(document)
                tech_paragraph.add_run("Tech: ").bold = True
                tech_paragraph.add_run(entry.tech_stack)

        self._add_docx_heading(document, "Education")
        for entry in self.profile.education:
            edu_paragraph = self._add_tight_paragraph(document)
            edu_paragraph.add_run(entry.institution).bold = True
            edu_paragraph.add_run(f" — {entry.degree} ({entry.graduation_date})")
            if entry.coursework:
                self._add_tight_paragraph(document, f"Relevant coursework: {entry.coursework}")

        self._add_docx_heading(document, "Skills")
        for group in skill_groups:
            skills_paragraph = self._add_tight_paragraph(document)
            skills_paragraph.add_run(f"{group['category']}: ").bold = True
            for i, item in enumerate(group["items"]):
                run = skills_paragraph.add_run(item["name"])
                run.bold = item["matched"]
                if i < len(group["items"]) - 1:
                    skills_paragraph.add_run(", ")

        if self.profile.achievements:
            self._add_docx_heading(document, "Achievements & Involvement")
            for achievement in self.profile.achievements:
                self._add_docx_bullet(document, achievement)

        if self.profile.certifications:
            self._add_docx_heading(document, "Certifications")
            for cert in self.profile.certifications:
                self._add_docx_bullet(document, cert)

        output_path = self.output_dir / f"{base_filename}.docx"
        document.save(str(output_path))
        return output_path

    @staticmethod
    def _add_docx_heading(document: Document, text: str):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(1)
        run = paragraph.add_run(text.upper())
        run.bold = True
        run.font.size = Pt(HEADING_FONT_SIZE)
        return paragraph

    @staticmethod
    def _add_tight_paragraph(document: Document, text: str = "", bold: bool = False, italic: bool = False):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        if text:
            run = paragraph.add_run(text)
            run.bold = bold
            run.italic = italic
        return paragraph

    @staticmethod
    def _add_docx_bullet(document: Document, text: str):
        paragraph = document.add_paragraph(text, style="List Bullet")
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        return paragraph

    # -- PDF ------------------------------------------------------------

    def _pdf_styles(self) -> Dict[str, ParagraphStyle]:
        leading = BODY_FONT_SIZE + 1.5

        return {
            "name": ParagraphStyle(
                "name", fontName=PDF_FONT_BOLD, fontSize=NAME_FONT_SIZE,
                alignment=1, spaceAfter=0,
            ),
            "contact": ParagraphStyle(
                "contact", fontName=PDF_FONT_REGULAR, fontSize=8, alignment=1, spaceAfter=0,
            ),
            "heading": ParagraphStyle(
                "heading", fontName=PDF_FONT_BOLD, fontSize=HEADING_FONT_SIZE,
                spaceBefore=4, spaceAfter=1,
            ),
            "body": ParagraphStyle(
                "body", fontName=PDF_FONT_REGULAR, fontSize=BODY_FONT_SIZE, leading=leading, spaceAfter=0,
            ),
            "bold_body": ParagraphStyle(
                "bold_body", fontName=PDF_FONT_BOLD, fontSize=BODY_FONT_SIZE,
                leading=leading, spaceAfter=0,
            ),
            "italic_body": ParagraphStyle(
                "italic_body", fontName=PDF_FONT_REGULAR, fontSize=BODY_FONT_SIZE,
                leading=leading, spaceAfter=0,
            ),
            "bullet": ParagraphStyle(
                "bullet", fontName=PDF_FONT_REGULAR, fontSize=BODY_FONT_SIZE, leading=leading,
                spaceAfter=0, leftIndent=10, firstLineIndent=-10,
            ),
        }

    def _render_pdf(
        self,
        tailored_summary: str,
        skill_groups: List[dict],
        base_filename: str,
    ) -> Path:
        register_pdf_fonts()
        styles = self._pdf_styles()
        story = []

        def esc(text: str) -> str:
            return xml_escape(text)

        story.append(Paragraph(esc(self.profile.full_name), styles["name"]))
        story.append(Paragraph(
            esc(f"{self.profile.email} | {self.profile.phone} | {self.profile.location}"),
            styles["contact"],
        ))
        story.append(Paragraph(
            esc(f"{self.profile.linkedin} | {self.profile.github} | {self.profile.portfolio}"),
            styles["contact"],
        ))

        story.append(Paragraph("SUMMARY", styles["heading"]))
        story.append(Paragraph(esc(tailored_summary), styles["body"]))

        story.append(Paragraph("WORK EXPERIENCE", styles["heading"]))
        for entry in self.profile.experience:
            story.append(Paragraph(
                esc(f"{entry.title} | {entry.company} — {entry.location}"), styles["bold_body"]
            ))
            story.append(Paragraph(esc(f"{entry.start_date} – {entry.end_date}"), styles["body"]))

            for subsection in entry.subsections:
                if subsection.heading:
                    story.append(Paragraph(esc(subsection.heading), styles["italic_body"]))
                for bullet in subsection.bullets:
                    story.append(Paragraph(f"• {esc(bullet)}", styles["bullet"]))

            if entry.tech_stack:
                story.append(Paragraph(
                    f"<b>Tech:</b> {esc(entry.tech_stack)}", styles["body"]
                ))

        story.append(Paragraph("EDUCATION", styles["heading"]))
        for entry in self.profile.education:
            story.append(Paragraph(
                f"<b>{esc(entry.institution)}</b> — {esc(entry.degree)} ({esc(entry.graduation_date)})",
                styles["body"],
            ))
            if entry.coursework:
                story.append(Paragraph(
                    f"Relevant coursework: {esc(entry.coursework)}", styles["body"]
                ))

        story.append(Paragraph("SKILLS", styles["heading"]))
        for group in skill_groups:
            items_markup = ", ".join(
                f"<b>{esc(item['name'])}</b>" if item["matched"] else esc(item["name"])
                for item in group["items"]
            )
            story.append(Paragraph(
                f"<b>{esc(group['category'])}:</b> {items_markup}", styles["body"]
            ))

        if self.profile.achievements:
            story.append(Paragraph("ACHIEVEMENTS &amp; INVOLVEMENT", styles["heading"]))
            for achievement in self.profile.achievements:
                story.append(Paragraph(f"• {esc(achievement)}", styles["bullet"]))

        if self.profile.certifications:
            story.append(Paragraph("CERTIFICATIONS", styles["heading"]))
            for cert in self.profile.certifications:
                story.append(Paragraph(f"• {esc(cert)}", styles["bullet"]))

        output_path = self.output_dir / f"{base_filename}.pdf"
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=LETTER,
            topMargin=COMPACT_MARGIN.inches * inch,
            bottomMargin=COMPACT_MARGIN.inches * inch,
            leftMargin=COMPACT_MARGIN.inches * inch,
            rightMargin=COMPACT_MARGIN.inches * inch,
        )
        doc.build(story)
        return output_path
