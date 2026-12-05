# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

# ===========================================
# Dockerfile para Gamification Service
# Points, Levels & Rankings - FastAPI
# ===========================================

FROM python:3.12-slim

# Metadata
LABEL maintainer="KRONLEARN Team"
LABEL service="gamification"
LABEL version="1.4.0"

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Working directory
WORKDIR /app

# psycopg[binary] y cryptography se instalan como wheels: no se necesitan gcc ni libpq-dev.

# Copy requirements and install Python dependencies
COPY kronlearn-shared /kronlearn-shared
RUN pip install --no-cache-dir /kronlearn-shared
COPY kronlearn-gamification-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (includes app/keys/jwt_public.pem)
COPY kronlearn-gamification-service/app ./app

# Create non-root user for security
RUN useradd -m -u 1000 kronlearn && chown -R kronlearn:kronlearn /app
USER kronlearn

# Health check: /ready verifica la base de datos; urlopen lanza excepción ante cualquier código >= 400.
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8002/ready', timeout=5)" || exit 1

# Expose port
EXPOSE 8002

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002", "--workers", "1"]
