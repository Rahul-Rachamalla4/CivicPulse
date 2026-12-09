# run.ps1 — Windows PowerShell alternative to `make`
# Usage: .\run.ps1 [target]
#   .\run.ps1          -> run (full pipeline)
#   .\run.ps1 test     -> run pytest
#   .\run.ps1 dashboard -> start Streamlit dashboard
#   .\run.ps1 ingest <file> -> load one monthly file

param(
    [string]$Target = "run",
    [string]$File   = ""
)

switch ($Target) {
    "run"       { python run_pipeline.py }
    "ingest"    {
        if (-not $File) { Write-Error "Usage: .\run.ps1 ingest <path\to\file>"; exit 1 }
        python -m pipeline.ingest $File
    }
    "validate"  { python -m pipeline.validate }
    "dashboard" { streamlit run dashboard/app.py }
    "test"      { python -m pytest -q }
    default     { Write-Error "Unknown target: $Target. Choose run|ingest|validate|dashboard|test" }
}
