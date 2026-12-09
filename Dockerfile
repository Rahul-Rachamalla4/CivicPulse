# ── CivicPulse – Phase 1 ──────────────────────────────────────────────────
# Base: Python 3.11 slim (matches the project stack requirement)
# Build:  docker build -t civicpulse .
# Run:    docker run --rm -v "$(pwd)/data:/app/data" civicpulse
#         (mounts your local data/ so the pipeline can read raw files)
# ---------------------------------------------------------------------------
FROM python:3.11-slim

# Install make (needed for CMD ["make","run"])
RUN apt-get update && apt-get install -y --no-install-recommends make \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (layer is cached unless requirements change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source (data/ is excluded by .dockerignore – mount it at runtime)
COPY . .

# Default: run the full pipeline stub.
# Override to run the dashboard: docker run ... civicpulse streamlit run dashboard/app.py
CMD ["make", "run"]
