# CivicPulse — Phase 1: Data Foundation and Service Analytics

**Client:** Aravali Estates Facility Services Pvt Ltd (simulated)  
**Release target:** v1.0.0  
**Objective:** Build a trusted analytical base from 12 months of service data across
14 Gurugram societies, so the client can verify association penalty deductions and
present evidence at two contract renewals in March.

---

## Stack
Python 3.11+, DuckDB over Parquet, Polars / pandas, pandera, Streamlit, pytest, Docker, GitHub Actions

---

## Quick start (Windows PowerShell)

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the pipeline stub (prints "stub OK" and exits 0)
python -m pipeline.run_all
# OR (if you have make installed)
make run

# 4. Run tests
python -m pytest -q
# OR
make test
```

**No `make` on Windows?** Use `run.ps1`:
```powershell
.\run.ps1              # full pipeline
.\run.ps1 test         # pytest
.\run.ps1 dashboard    # start Streamlit
.\run.ps1 ingest data\raw\<file>   # load one month
```

---

## Mac / Linux

```bash
source .venv/bin/activate
pip install -r requirements.txt
make run       # or: python -m pipeline.run_all
make test
```

---

## Available `make` targets

| Target | What it does |
|--------|-------------|
| `make run` | Full pipeline: ingest → validate → build tables (stub in Week 1) |
| `make ingest FILE=data/raw/<file>` | Load one monthly file (safe to repeat) |
| `make validate` | Run validation checks |
| `make dashboard` | Start Streamlit dashboard on http://localhost:8501 |
| `make test` | Run pytest |

---

## Docker

```bash
# Build
docker build -t civicpulse .

# Run pipeline (mount your data directory)
docker run --rm -v "$(pwd)/data:/app/data" civicpulse

# Run dashboard
docker run --rm -p 8501:8501 -v "$(pwd)/data:/app/data" civicpulse \
    streamlit run dashboard/app.py --server.address=0.0.0.0
```

To deploy on Streamlit Community Cloud: push to GitHub, connect the repo at
https://share.streamlit.io, set the main file to `dashboard/app.py`.

---

## Folder layout

```
pipeline/      ingest.py, validate.py — loading and checking
sql/           warehouse table definitions (facts, dimensions, daily)
metrics/       every metric defined once, imported everywhere
dashboard/     Streamlit app
tests/         unit tests (synthetic data only, never real files)
docs/          open_questions.md, requirements_summary.md, design.md, report.md
data/raw/      raw monthly files  ← NOT in Git, mount at runtime
data/clean/    DuckDB database    ← NOT in Git, mount at runtime
notebooks/     exploration only   ← clear outputs before committing
```

---

## Team workflow

- One branch per task: `task/<name>` — never commit directly to `main`.
- Pull request + one reviewer before merging.
- Small commits with imperative messages (`Add idempotent month loader`).
- Never commit: data files, `*.parquet`, `*.duckdb`, `.env`, secrets, notebooks with outputs.
- CI runs `pytest` on every push (see `.github/workflows/ci.yml`).

---

## Documentation

| File | Contents |
|------|----------|
| `docs/open_questions.md` | Questions for the client before Week 2 coding starts |
| `docs/requirements_summary.md` | Client question, functional requirements, data dictionary, traceability |
| `docs/design.md` | Data flow diagram, table list, metric definitions, validation rules, risks |
| `docs/reproduce_figures.md` | SQL queries that reproduce every dashboard figure (Week 3) |
| `docs/report.md` | Findings report for client management (Week 4) |
| `docs/mentor_notes.md` | Module-by-module explanation + 10 review Q&A for the intern (Week 4) |
