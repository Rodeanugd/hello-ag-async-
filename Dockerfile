FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini .
EXPOSE 8000
# Default command runs the web service. The App Platform worker component
# overrides this with `python -m app.worker`. Migrations run once on web boot,
# retrying until the database accepts connections (the DB may not be ready the
# instant the container starts — true both for local compose and DO).
CMD ["sh", "-c", "for i in $(seq 1 30); do alembic upgrade head && break; echo 'waiting for database...'; sleep 2; done; uvicorn app.main:app --host 0.0.0.0 --port 8000"]
