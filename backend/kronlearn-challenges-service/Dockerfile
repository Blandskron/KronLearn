# Copyright (c) 2025-2026 Blandskron SpA
# SPDX-License-Identifier: MIT

# ===========================================
# Dockerfile para Challenges Service
# User-to-User Challenges - FastAPI
# ===========================================

FROM python:3.12-slim

# Metadata
LABEL maintainer="KRONLEARN Team"
LABEL service="challenges"
LABEL version="2.0.0"

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY kronlearn-shared /kronlearn-shared
RUN pip install --no-cache-dir /kronlearn-shared
COPY kronlearn-challenges-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (JWT public key mounted at /keys/jwt_public.pem in runtime)
COPY kronlearn-challenges-service/app ./app

# Create non-root user for security
RUN useradd -m -u 1000 kronlearn && chown -R kronlearn:kronlearn /app
USER kronlearn

# Health check against /ready with strict HTTP 200 verification and 5s timeout
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import sys, urllib.request; r = urllib.request.urlopen('http://localhost:8030/ready', timeout=5); sys.exit(0 if r.status == 200 else 1)"

# Expose port
EXPOSE 8030

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8030", "--workers", "1"]
