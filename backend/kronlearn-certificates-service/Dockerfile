# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

# ===========================================
# Dockerfile para Certificates Service
# PDF Certificate Generation - FastAPI + WeasyPrint
# ===========================================

FROM python:3.12-slim

# Metadata
LABEL maintainer="KRONLEARN Team"
LABEL service="certificates"
LABEL version="1.0"

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Working directory
WORKDIR /app

# Install system dependencies (WeasyPrint requires special libraries)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    libpangocairo-1.0-0 \
    libpangoft2-1.0-0 \
    libcairo2 \
    libffi-dev \
    shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY kronlearn-shared /kronlearn-shared
RUN pip install --no-cache-dir /kronlearn-shared
COPY kronlearn-certificates-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (includes app/keys/jwt_public.pem)
COPY kronlearn-certificates-service/app ./app

# Create necessary directories
RUN mkdir -p data/certificates

# Create non-root user for security
RUN useradd -m -u 1000 kronlearn && chown -R kronlearn:kronlearn /app
USER kronlearn

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; r = requests.get('http://localhost:8008/ready', timeout=5); r.raise_for_status()" || exit 1

# Expose port
EXPOSE 8008

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8008", "--workers", "1"]
