FROM python:3.13-slim

WORKDIR /db
RUN pip install --no-cache-dir alembic>=1.14.0 sqlalchemy>=2.0.30 psycopg[binary]>=3.2.0

COPY . .
CMD ["python", "scripts/db_manager.py", "install"]
