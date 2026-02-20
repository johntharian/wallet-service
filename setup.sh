#!/usr/bin/env bash
# ============================================================
# Wallet Service - Setup Script
# ============================================================
# This script:
#   1. Waits for PostgreSQL to be ready
#   2. Creates the database (if it doesn't exist)
#   3. Starts the app (which auto-creates tables)
#   4. Runs the seed script
# ============================================================

set -euo pipefail

# Configuration
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_USER="${DB_USER:-wallet_user}"
DB_PASS="${DB_PASS:-wallet_pass}"
DB_NAME="${DB_NAME:-wallet_db}"

export PGPASSWORD="$DB_PASS"

echo "Wallet Service - Setup"
echo "======================="

# Wait for PostgreSQL
echo "Waiting for PostgreSQL at $DB_HOST:$DB_PORT..."
for i in $(seq 1 30); do
    if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" > /dev/null 2>&1; then
        echo "PostgreSQL is ready!"
        break
    fi
    if [ "$i" -eq 30 ]; then
        echo "PostgreSQL did not become ready in time. Exiting."
        exit 1
    fi
    sleep 1
done

# Create database if it doesn't exist (Skip on Render since they provision it for us)
if [ "${RENDER_DEPLOY:-}" != "true" ]; then
    echo "Ensuring database '$DB_NAME' exists..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -tc \
        "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1 || \
        psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -c \
        "CREATE DATABASE $DB_NAME"
    echo "Database ready."
else
    echo "Running on Render.com. Database provisioning is handled by infrastructure."
fi

# Start the application (creates tables via lifespan)
echo "Starting the wallet service..."
python -c "
import asyncio
from app.database import engine, Base

async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print('Tables created.')

asyncio.run(create_tables())
"

# Run seed script
echo "Running seed script..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f seed.sql
echo "Seed data loaded."

echo ""
echo "========================================"
echo "Setup complete! Starting server..."
echo "========================================"

# Start uvicorn
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
