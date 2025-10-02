# ============================================================================
# Dockerfile for Airline Complaint API
# ============================================================================
# This file defines how to build a Docker container for the API

# Step 1: Start from Python 3.11 base image (slim version = smaller size)
FROM python:3.11-slim

# Step 2: Set metadata (optional but good practice)
LABEL maintainer="your-email@example.com"
LABEL description="Airline Complaint Management API"

# Step 3: Set working directory inside container
# All commands will run from /app
WORKDIR /app

# Step 4: Install system dependencies (needed for PostgreSQL client)
# psycopg2 needs these libraries to connect to PostgreSQL
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Step 5: Copy requirements.txt FIRST (Docker layer caching)
# Why first? If requirements don't change, Docker reuses this layer (faster builds)
COPY requirements.txt .

# Step 6: Install Python dependencies
# --no-cache-dir = don't store cache (smaller image)
RUN pip install --no-cache-dir -r requirements.txt

# Step 7: Copy all application code into container
# This copies everything from mini_POC_1/ to /app/
COPY . .

# Step 8: Make entrypoint script executable
# We'll create this script next
RUN chmod +x entrypoint.sh

# Step 9: Expose port 8080 (GCP Cloud Run default)
# This tells Docker that the app uses port 8080
# Doesn't actually publish the port (docker-compose does that)
EXPOSE 8080

# Step 10: Set environment variables (can be overridden by docker-compose)
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production

# Step 11: Default command (will be overridden by entrypoint.sh in docker-compose)
# Uses PORT environment variable if set (for Cloud Run), defaults to 8080
CMD exec uvicorn api:app --host 0.0.0.0 --port ${PORT:-8080}

# ============================================================================
# How this works:
# 1. Docker reads this file top to bottom
# 2. Each step creates a "layer" (like a snapshot)
# 3. Layers are cached - if nothing changes, Docker reuses them
# 4. Final result is an "image" (template) for your API container
# ============================================================================
