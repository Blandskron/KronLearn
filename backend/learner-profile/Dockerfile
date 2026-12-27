FROM python:3.13-slim

WORKDIR /app
RUN addgroup --system kronlearn && adduser --system --ingroup kronlearn kronlearn

COPY shared /shared
RUN pip install --no-cache-dir /shared
COPY learner-profile/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY learner-profile/app ./app
USER kronlearn
EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
