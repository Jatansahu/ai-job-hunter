# AI Job Hunter

Scrapes open Data/Analytics Engineering roles from Greenhouse and Lever, scores them against your resume, tracks them in CSV, and generates tailored resumes/cover letters. Includes a Streamlit dashboard for browsing and updating application status.

## Setup

```bash
cd ai-job-hunter
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Edit before your first run:
- `config/companies.yaml` — Greenhouse/Lever company slugs to scrape, keywords, locations, max experience, freshness window (`freshness_hours`), and per-company job cap (`max_jobs_per_company`)
- `resume/profile.yaml` — your resume content (name, contact, experience, skills) used to generate tailored documents
- `config/resume.yaml` — skills/titles/locations/experience used only for match *scoring* (kept separate from `resume/profile.yaml`, which holds full document content)

## Usage

```bash
python main.py scrape                                          # scrape configured companies, score, update data/jobs.csv
python main.py summary                                         # show tracker counts without scraping
python main.py export                                          # export data/jobs.csv to reports/jobs_export.xlsx
python main.py dashboard                                       # launch the Streamlit dashboard (localhost:8501)
python main.py resume --apply-url "<url>" [--formats pdf]      # generate a tailored resume for one tracked job
python main.py cover-letter --apply-url "<url>"                # generate a tailored cover letter
```

`--apply-url` is the `apply_url` value from `data/jobs.csv` for the job you want a document for. `--formats` accepts `markdown`, `docx`, and/or `pdf` (default: all).

Generated files land in `reports/resumes/` and `reports/cover_letters/`; logs go to `logs/job_hunter.log`.

### Dashboard

`python main.py dashboard` opens a browser tab with:
- KPI summary (total/applied/interview/rejected, average match score)
- Filters by status, company, and minimum match score
- An editable table — change `status`/`notes` and click **Save changes** to write back to the CSV
- Buttons to trigger a scrape, export to Excel, and generate a resume/cover letter for a selected job

## Running tests

```bash
python -m pytest tests/ -v
```

## Limitations

- **Storage is CSV**, not a database — fine for personal use, but concurrent writes (e.g. dashboard + CLI running at once) aren't safe.
- **Job sources are Greenhouse and Lever only.** LinkedIn is not scraped — it prohibits automated scraping in its ToS and actively blocks it; doing so risks account bans. No other job boards are integrated yet.
- **Company coverage depends on the ATS platform.** Only companies that publicly use Greenhouse or Lever can be added to `config/companies.yaml`; many companies (especially in India) use other platforms (Darwinbox, Keka, in-house portals) that this tool can't reach. The current list is India-focused but was verified against each company's actual job data at one point in time — companies do migrate ATS platforms, so a slug that works today may 404 later.
- **The 24-hour freshness filter (`freshness_hours: 24`) is strict by design** — most real postings are older than that, so `scrape` may often return 0 new jobs. Raise or remove `freshness_hours` in `config/companies.yaml` if you want more results. A posting whose date can't be parsed is treated as "too old" rather than silently passing.
- **"Posted date" is best-effort.** Greenhouse uses `first_published` (falls back to `updated_at` if missing); Lever uses its actual `createdAt` timestamp.
- **Experience requirements are parsed from the job description text** via regex for explicit numbers (e.g. "3-5 years", "5+ years"). Postings that only imply seniority through wording (e.g. "Senior") without stating a number are left as "Not Specified" rather than guessed — wording alone is deliberately never used to infer a number.
- **`max_jobs_per_company` (default 3)** keeps one high-volume company (e.g. Paytm) from crowding out smaller ones — it keeps the most recently posted N per company, dropping the rest.
- **PDF/DOCX resumes are tuned to fit one page** based on the current profile content; if you significantly grow `resume/profile.yaml` (more roles, more bullets), it may spill onto a second page and need retuning.
- No authentication, multi-user support, or scheduling (e.g. daily cron) is built in — it's a single-user CLI/dashboard tool you run manually.
