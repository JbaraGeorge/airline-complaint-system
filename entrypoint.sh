#!/bin/bash
# ============================================================================
# Entrypoint Script for API Container
# ============================================================================
# This script runs when the API container starts
# It ensures proper startup sequence:
#   1. Wait for PostgreSQL to be ready
#   2. Initialize database (create DB + tables)
#   3. Start the API

set -e  # Exit immediately if any command fails

echo "========================================="
echo "Starting Airline Complaint API"
echo "========================================="

# ============================================================================
# Step 1: Wait for PostgreSQL to be ready
# ============================================================================
echo ""
echo "[1/3] Waiting for PostgreSQL to be ready..."

# Extract database host from DATABASE_URL
# Format: postgresql://user:password@HOST:port/database
DB_HOST=$(echo $DATABASE_URL | sed -n 's/.*@\(.*\):.*/\1/p')

# Counter for attempts
MAX_ATTEMPTS=30
ATTEMPT=1

# Loop until PostgreSQL is ready or max attempts reached
while ! pg_isready -h "$DB_HOST" -U postgres > /dev/null 2>&1; do
    if [ $ATTEMPT -eq $MAX_ATTEMPTS ]; then
        echo "ERROR: PostgreSQL is not ready after $MAX_ATTEMPTS attempts"
        echo "Please check if the database container is running"
        exit 1
    fi

    echo "   Attempt $ATTEMPT/$MAX_ATTEMPTS: PostgreSQL is not ready yet, waiting..."
    sleep 1
    ATTEMPT=$((ATTEMPT + 1))
done

echo "   PostgreSQL is ready! ✓"

# ============================================================================
# Step 2: Initialize Database (Create DB + Tables)
# ============================================================================
echo ""
echo "[2/3] Initializing database..."
echo "   Running init_db.py to create database and tables..."

# Run init_db.py
# This script creates the database if it doesn't exist
# Then creates all tables (tickets, conversation_history, analytics)
python init_db.py

if [ $? -eq 0 ]; then
    echo "   Database initialization complete! ✓"
else
    echo "   ERROR: Database initialization failed!"
    exit 1
fi

# ============================================================================
# Step 3: Start the API
# ============================================================================
echo ""
echo "[3/3] Starting API server..."
echo "   API will be available at http://localhost:\${PORT:-8080}"
echo "   Documentation at http://localhost:\${PORT:-8080}/docs"
echo ""
echo "========================================="
echo "API Starting..."
echo "========================================="

# Start the API using uvicorn
# --host 0.0.0.0 = Listen on all interfaces (accessible from outside container)
# --port ${PORT:-8080} = Use PORT env var (GCP Cloud Run) or default to 8080
# --reload = Auto-reload on code changes (good for development)
exec python -m uvicorn api:app --host 0.0.0.0 --port ${PORT:-8080} --reload

# ============================================================================
# Notes:
# - 'exec' replaces the shell with uvicorn (proper signal handling)
# - Script exits if any command fails (set -e)
# - Waits up to 30 seconds for PostgreSQL to be ready
# ============================================================================
