# CivicPulse

A team Python project for analysing service-request data.  
Stack: Python 3.11+, DuckDB, Polars, pandas, pandera, Streamlit, pytest, Docker, GitHub Actions.

---

## 1. Install the tools

Install each tool before you clone the repository.

| Tool | Minimum version | Download |
|------|-----------------|---------|
| Python | 3.11 | https://www.python.org/downloads/ |
| Git | any recent | https://git-scm.com/downloads |
| Docker Desktop | any recent | https://www.docker.com/products/docker-desktop |
| VS Code | any recent | https://code.visualstudio.com/ |

After installing, confirm both are on your PATH:

```powershell
python --version && git --version
```

Expected output: `Python 3.11.x` (or newer) and `git version 2.x.x`.

---

## 2. Clone the team repository

**One teammate** creates the GitHub repository:

1. Go to https://github.com/new.
2. Name the repository `CivicPulse`, set it to **Private**.
3. Push the existing local project: follow the commands GitHub shows under *"push an existing repository"*.
4. Go to **Settings → Branches** and add a branch protection rule for `main`:
   - Require a pull request before merging.
   - Require at least one approving review.
5. Go to **Settings → Collaborators** and invite every teammate by their GitHub username.

**Every other teammate** then clones:

```powershell
git clone <your-team-repo-url>
cd CivicPulse
```

---

## 3. Make a virtual environment

Run these commands from the project root on **Windows PowerShell**:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks the script, run this once first:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Verify the environment is using Python 3.11 or newer:

```powershell
python --version
```

The path shown by `where python` should be inside `.venv\Scripts\`.

---

## 4. Install and lock the packages

Install the project dependencies:

```powershell
pip install duckdb polars pandas pandera streamlit pytest
```

Lock the exact versions so every teammate uses the same packages:

```powershell
pip freeze > requirements.txt
```

Commit `requirements.txt` to Git. To restore the same environment on another machine:

```powershell
pip install -r requirements.txt
```

---

## 5. Get one month of data

1. Go to the NYC TLC trip record page:  
   https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

2. Download **one month** of Yellow Taxi Trip Records (`.parquet` format).

3. Download the **Taxi Zone Lookup** CSV from the same page.

4. Place both files in `data/raw/`.

Data files must **never** be committed to Git. They are listed in `.gitignore` and must be downloaded locally by each team member. Mount the `data/` directory at runtime when using Docker.

---

## 6. One command per step

The pipeline is designed to run in three stages. Future `make` targets are:

```powershell
make ingest      # load raw files into DuckDB
make validate    # run data-quality checks
make dashboard   # start the Streamlit dashboard
```

These targets are stubs or not yet fully implemented. For the current Week 1 task, the working command is:

```powershell
python run_pipeline.py
```

Expected output:

```
CivicPulse pipeline stub OK (Python 3.11.x)
Next steps: ingest -> validate -> build SQL tables -> dashboard
```

This command exits with code 0 and confirms the environment is correctly set up. Full ingestion, validation, and dashboard functionality will be added in later weeks.

### AEFS monthly load

To load one AEFS monthly service-request CSV into DuckDB:

```powershell
python run_pipeline.py ingest
```

This command:
- Finds the first monthly file matching `AEFS_requests_20??_??.csv` in `data/raw/`
- Parses three mixed timestamp formats: `dd-mm-yyyy HH:MM`, `dd/mm/yy HH:MM AM/PM`, `yyyy-mm-ddTHH:MM:SS`
- Validates rows and splits into loaded vs set-aside (missing req_no, bad timestamps, completed_before_raised, duplicate_req_no)
- Loads into DuckDB in one transaction (idempotent: safe to re-run)
- Prints a run_log entry showing rows_read, rows_loaded, rows_set_aside, and a breakdown by reject reason

Expected run_log row for `AEFS_requests_2025_11.csv`:

```
run_id  run_at                      source_file                rows_read  rows_loaded  rows_set_aside  status
1       2026-12-18 19:42:18.472316  AEFS_requests_2025_11.csv  2321       2230         91              loaded
```

The reconciliation invariant `rows_read = rows_loaded + rows_set_aside` is enforced before commit.

---

## 7. Test on every push

GitHub Actions runs `pytest` automatically on every push to any branch and on every pull request targeting `main`. The workflow file is at `.github/workflows/ci.yml`.

Tests use **synthetic data only** — never real data files.

The core row-count invariant that will be enforced once real validation is in place:

```
input rows = loaded rows + quarantined rows
```

This guarantees no rows are silently dropped. A failing row is quarantined with a reason code rather than deleted.

To run the test suite locally:

```powershell
python -m pytest -q
```

---

## Folder structure

```
.github/workflows/  ci.yml — GitHub Actions CI workflow
dashboard/          app.py — Streamlit dashboard
data/raw/           raw monthly input files (not in Git)
data/clean/         DuckDB database (not in Git)
docs/               design.md, open_questions.md
metrics/            measures.py — shared KPI and SLA definitions
pipeline/           ingest.py, validate.py, load_all_months.py, build_warehouse.py
report/             findings.md, generate_charts.py, validate_report.py,
                    build_report_assets.py, charts/ (6 PNG charts)
sql/                dim_*.sql, fact_requests.sql, daily_summary.sql,
                    hourly_demand.sql, findings_queries.sql
tests/              test_smoke.py, test_pipeline.py, test_load_all_months.py,
                    test_measures.py, test_findings_queries.py,
                    test_repeat_load.py, test_sql_warehouse.py
Dockerfile          container setup
Makefile            convenience commands
requirements.txt    Python dependencies
```

---

## Team Git workflow

1. One repository for the entire team.
2. Every teammate commits using their own GitHub account.
3. Never commit directly to `main`.
4. Create a branch for each task: `task/<short-name>` (e.g. `task/add-ingest`).
5. Open a Pull Request for every task.
6. Request a teammate's review before merging.
7. Use small commits with clear messages (e.g. `Add pipeline stub entry point`).
8. Never commit passwords, API keys, tokens or credentials.
9. Never commit raw data files or notebooks with large outputs.
10. Clear notebook outputs before committing.
