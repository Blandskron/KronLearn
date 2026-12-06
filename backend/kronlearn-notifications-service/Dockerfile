# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

# ===========================================
# Dockerfile para Notifications Service
# In-App Notifications - FastAPI
# ===========================================

FROM python:3.12-slim

# Metadata
LABEL maintainer="KRONLEARN Team"
LABEL service="notifications"
LABEL version="1.0"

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
COPY kronlearn-notifications-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (la clave pública JWT llega por volumen en /keys)
COPY kronlearn-notifications-service/app ./app

# Create non-root user for security
RUN useradd -m -u 1000 kronlearn && chown -R kronlearn:kronlearn /app
USER kronlearn

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8005/ready', timeout=5)" || exit 1

# Expose port
EXPOSE 8005

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8005", "--workers", "1"]
