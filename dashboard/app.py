import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from job_hunter.models.job import Job  # noqa: E402
from job_hunter.services.cover_letter_generator import CoverLetterGenerator  # noqa: E402
from job_hunter.services.job_service import JobService  # noqa: E402
from job_hunter.services.resume_generator import ResumeGenerator  # noqa: E402
from job_hunter.tracker.csv_tracker import CSVTracker  # noqa: E402
from job_hunter.tracker.excel_exporter import ExcelExporter  # noqa: E402

STATUS_OPTIONS = ["New", "Applied", "Interview", "Rejected"]

st.set_page_config(page_title="AI Job Hunter", layout="wide")


@st.cache_resource
def get_tracker() -> CSVTracker:
    return CSVTracker()


def load_jobs_df(tracker: CSVTracker) -> pd.DataFrame:
    """Read all tracked jobs fresh from the CSV on every call (no caching, so
    edits made via the CLI or a scrape are always reflected)."""
    rows = tracker.get_all_jobs()
    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df["match_score"] = pd.to_numeric(df["match_score"], errors="coerce").fillna(0.0)
    return df


def render_metrics(df: pd.DataFrame) -> None:
    total = len(df)
    applied = int((df["status"] == "Applied").sum()) if total else 0
    interview = int((df["status"] == "Interview").sum()) if total else 0
    rejected = int((df["status"] == "Rejected").sum()) if total else 0
    avg_score = round(df["match_score"].mean(), 1) if total else 0.0

    columns = st.columns(5)
    columns[0].metric("Total Jobs", total)
    columns[1].metric("Applied", applied)
    columns[2].metric("Interview", interview)
    columns[3].metric("Rejected", rejected)
    columns[4].metric("Avg Match Score", avg_score)


def render_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")

    statuses = st.sidebar.multiselect("Status", STATUS_OPTIONS, default=STATUS_OPTIONS)
    company_options = sorted(df["company"].unique()) if not df.empty else []
    companies = st.sidebar.multiselect("Company", company_options)
    min_score = st.sidebar.slider("Minimum match score", 0, 100, 0)

    if df.empty:
        return df

    filtered = df[df["status"].isin(statuses)]
    if companies:
        filtered = filtered[filtered["company"].isin(companies)]
    filtered = filtered[filtered["match_score"] >= min_score]

    return filtered


def render_actions(tracker: CSVTracker) -> None:
    st.sidebar.header("Actions")

    if st.sidebar.button("🔄 Scrape new jobs"):
        with st.spinner("Scraping configured sources..."):
            result = JobService().run()
        st.sidebar.success(
            f"Scraped {result['scraped']}, added {result['added']} "
            f"({result['elapsed_seconds']}s)"
        )
        st.rerun()

    if st.sidebar.button("📊 Export to Excel"):
        path = ExcelExporter(tracker=tracker).export()
        with open(path, "rb") as f:
            st.sidebar.download_button(
                "Download jobs_export.xlsx", f.read(), file_name=path.name
            )


def render_table_and_edits(tracker: CSVTracker, df: pd.DataFrame) -> None:
    st.subheader(f"Tracked Jobs ({len(df)})")

    if df.empty:
        st.info("No jobs tracked yet. Run a scrape from the sidebar to get started.")
        return

    display_df = df.sort_values("match_score", ascending=False).reset_index(drop=True)

    edited_df = st.data_editor(
        display_df,
        column_config={
            "status": st.column_config.SelectboxColumn("status", options=STATUS_OPTIONS),
            "apply_url": st.column_config.LinkColumn("apply_url"),
            "match_score": st.column_config.NumberColumn("match_score", format="%.2f"),
        },
        disabled=[c for c in display_df.columns if c not in ("status", "notes")],
        hide_index=True,
        width="stretch",
        key="jobs_editor",
    )

    if st.button("💾 Save changes"):
        changed = 0
        for _, row in edited_df.iterrows():
            original = display_df.loc[display_df["apply_url"] == row["apply_url"]].iloc[0]
            if row["status"] != original["status"] or row["notes"] != original["notes"]:
                tracker.update_job(Job.from_dict(row.to_dict()))
                changed += 1

        st.success(f"Saved {changed} change(s).")
        st.rerun()


def render_document_generation(df: pd.DataFrame) -> None:
    st.subheader("Generate Application Documents")

    if df.empty:
        return

    options = {f"{row['company']} — {row['title']}": row["apply_url"] for _, row in df.iterrows()}
    label = st.selectbox("Select a job", list(options.keys()))
    apply_url = options[label]
    job = Job.from_dict(df.loc[df["apply_url"] == apply_url].iloc[0].to_dict())

    col1, col2 = st.columns(2)

    if col1.button("📄 Generate Resume"):
        for fmt, path in ResumeGenerator().generate(job).items():
            with open(path, "rb") as f:
                st.download_button(
                    f"Download {fmt} resume", f.read(), file_name=path.name, key=f"resume_{fmt}"
                )

    if col2.button("✉️ Generate Cover Letter"):
        for fmt, path in CoverLetterGenerator().generate(job).items():
            with open(path, "rb") as f:
                st.download_button(
                    f"Download {fmt} cover letter",
                    f.read(),
                    file_name=path.name,
                    key=f"cover_letter_{fmt}",
                )


def main() -> None:
    st.title("🎯 AI Job Hunter Dashboard")

    tracker = get_tracker()
    df = load_jobs_df(tracker)

    render_metrics(df)
    filtered_df = render_filters(df)
    render_actions(tracker)
    render_table_and_edits(tracker, filtered_df)
    render_document_generation(filtered_df)


if __name__ == "__main__":
    main()
