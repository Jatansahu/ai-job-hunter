import argparse
import subprocess
import sys
from pathlib import Path

from loguru import logger

from job_hunter.models.job import Job
from job_hunter.services.cover_letter_generator import CoverLetterGenerator
from job_hunter.services.job_service import JobService
from job_hunter.services.resume_generator import ResumeGenerator
from job_hunter.tracker.csv_tracker import CSVTracker
from job_hunter.tracker.excel_exporter import ExcelExporter
from job_hunter.utils.logging_setup import configure_logging


def _cmd_scrape(_args: argparse.Namespace) -> None:
    result = JobService().run()

    logger.info("========== Scraping Summary ==========")
    logger.info("Total jobs scraped : {}", result["scraped"])
    logger.info("New jobs added     : {}", result["added"])
    logger.info("Execution time     : {}s", result["elapsed_seconds"])

    _log_tracker_summary(result["tracker"])


def _cmd_summary(_args: argparse.Namespace) -> None:
    summary = CSVTracker().summary()
    _log_tracker_summary(summary)


def _cmd_export(_args: argparse.Namespace) -> None:
    ExcelExporter().export()


def _cmd_dashboard(_args: argparse.Namespace) -> None:
    dashboard_path = Path(__file__).resolve().parent / "dashboard" / "app.py"
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(dashboard_path)], check=True)


def _cmd_resume(args: argparse.Namespace) -> None:
    job = _find_job_by_apply_url(args.apply_url)
    ResumeGenerator().generate(job, formats=args.formats)


def _cmd_cover_letter(args: argparse.Namespace) -> None:
    job = _find_job_by_apply_url(args.apply_url)
    CoverLetterGenerator().generate(job, formats=args.formats)


def _find_job_by_apply_url(apply_url: str) -> Job:
    tracker = CSVTracker()

    for row in tracker.get_all_jobs():
        if row.get("apply_url") == apply_url:
            return Job.from_dict(row)

    raise ValueError(f"No tracked job found with apply_url: {apply_url}")


def _log_tracker_summary(summary: dict) -> None:
    logger.info("========== CSV Tracker Summary ==========")
    logger.info("Total Jobs : {}", summary["total"])
    logger.info("Applied    : {}", summary["applied"])
    logger.info("Interview  : {}", summary["interview"])
    logger.info("Rejected   : {}", summary["rejected"])


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="job_hunter", description="AI Job Hunter CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("scrape", help="Scrape configured sources and update the tracker.")
    subparsers.add_parser("summary", help="Show the current tracker summary.")
    subparsers.add_parser("export", help="Export tracked jobs to a formatted Excel file.")
    subparsers.add_parser("dashboard", help="Launch the Streamlit tracking dashboard.")

    for name, help_text in (
        ("resume", "Generate a tailored resume for a tracked job."),
        ("cover-letter", "Generate a tailored cover letter for a tracked job."),
    ):
        subparser = subparsers.add_parser(name, help=help_text)
        subparser.add_argument(
            "--apply-url",
            required=True,
            help="apply_url of the tracked job (as stored in data/jobs.csv).",
        )
        subparser.add_argument(
            "--formats",
            nargs="+",
            choices=["markdown", "docx", "pdf"],
            default=["markdown", "docx"],
            help="Which formats to generate (default: both).",
        )

    return parser


COMMANDS = {
    "scrape": _cmd_scrape,
    "summary": _cmd_summary,
    "export": _cmd_export,
    "dashboard": _cmd_dashboard,
    "resume": _cmd_resume,
    "cover-letter": _cmd_cover_letter,
}


def main():
    configure_logging()

    parser = _build_parser()
    args = parser.parse_args()

    COMMANDS[args.command](args)


if __name__ == "__main__":
    main()
