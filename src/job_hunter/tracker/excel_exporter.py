from pathlib import Path
from typing import List, Optional

from loguru import logger
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from job_hunter.tracker.csv_tracker import CSVTracker

HEADER_FILL = PatternFill(start_color="D9D9D9", end_color="D9D9D9", fill_type="solid")
HIGH_MATCH_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
APPLIED_FILL = PatternFill(start_color="BDD7EE", end_color="BDD7EE", fill_type="solid")
INTERVIEW_FILL = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
REJECTED_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

HIGH_MATCH_THRESHOLD = 80.0

STATUS_FILLS = {
    "Applied": APPLIED_FILL,
    "Interview": INTERVIEW_FILL,
    "Rejected": REJECTED_FILL,
}


class ExcelExporter:
    """Exports tracked jobs from the CSV tracker into a formatted Excel workbook."""

    def __init__(
        self,
        tracker: Optional[CSVTracker] = None,
        output_path: Path = Path("reports/jobs_export.xlsx"),
    ):
        self.tracker = tracker or CSVTracker()
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def export(self) -> Path:
        """Export all tracked jobs to an Excel file, sorted by match score.

        Returns:
            The path to the generated .xlsx file.
        """
        jobs = self.tracker.get_all_jobs()
        jobs.sort(key=lambda job: self._parse_match_score(job), reverse=True)

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Jobs"

        if not jobs:
            logger.info("No jobs to export; writing an empty workbook to {}", self.output_path)
            workbook.save(str(self.output_path))
            return self.output_path

        fieldnames = list(jobs[0].keys())
        self._write_header(worksheet, fieldnames)
        self._write_rows(worksheet, fieldnames, jobs)
        self._auto_size_columns(worksheet, fieldnames)

        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        workbook.save(str(self.output_path))
        logger.info("Exported {} jobs to {}", len(jobs), self.output_path)
        return self.output_path

    def _write_header(self, worksheet: Worksheet, fieldnames: List[str]) -> None:
        for col_index, field in enumerate(fieldnames, start=1):
            cell = worksheet.cell(row=1, column=col_index, value=field)
            cell.font = Font(bold=True)
            cell.fill = HEADER_FILL

    def _write_rows(self, worksheet: Worksheet, fieldnames: List[str], jobs: List[dict]) -> None:
        for row_index, job in enumerate(jobs, start=2):
            fill = self._row_fill(job)

            for col_index, field in enumerate(fieldnames, start=1):
                cell = worksheet.cell(row=row_index, column=col_index, value=job.get(field, ""))
                if fill:
                    cell.fill = fill

    def _row_fill(self, job: dict) -> Optional[PatternFill]:
        status = job.get("status", "")
        if status in STATUS_FILLS:
            return STATUS_FILLS[status]

        if self._parse_match_score(job) > HIGH_MATCH_THRESHOLD:
            return HIGH_MATCH_FILL

        return None

    def _auto_size_columns(self, worksheet: Worksheet, fieldnames: List[str]) -> None:
        for col_index, field in enumerate(fieldnames, start=1):
            column_letter = get_column_letter(col_index)
            max_length = max(
                (len(str(cell.value)) for cell in worksheet[column_letter] if cell.value is not None),
                default=len(field),
            )
            worksheet.column_dimensions[column_letter].width = min(max_length + 2, 60)

    @staticmethod
    def _parse_match_score(job: dict) -> float:
        try:
            return float(job.get("match_score", 0.0))
        except (TypeError, ValueError):
            return 0.0
