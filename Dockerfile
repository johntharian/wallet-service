# ── Build stage ──────────────────────────────────────
FROM python:3.12-slim AS base

# Install PostgreSQL client (for psql in setup.sh and pg_isready)
RUN apt-get update && \
    apt-get install -y --no-install-recommends postgresql-client && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Install Python dependencies ─────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Copy application code ───────────────────────────
COPY . .

# ── Make setup script executable ─────────────────────
RUN chmod +x setup.sh

# ── Expose port ──────────────────────────────────────
EXPOSE 8000

# ── Run ──────────────────────────────────────────────
CMD ["./setup.sh"]
