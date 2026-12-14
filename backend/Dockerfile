FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

WORKDIR /app

# Install Poetry 2.x (matches poetry.lock format)
RUN pip install --no-cache-dir "poetry>=2.0,<3.0"

# Install production dependencies first for Docker layer caching
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root --no-ansi

# Copy application code, Alembic configuration, and migrations
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
COPY run.py ./
COPY entrypoint.sh ./

# Prepare SQLite persistence directory and run as non-root user
RUN mkdir -p /app/instance \
    && chmod +x /app/entrypoint.sh \
    && useradd --create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/patients', timeout=3)" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
