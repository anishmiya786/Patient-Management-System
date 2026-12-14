#!/usr/bin/env sh
set -eu

# Apply Alembic database migrations before starting the WSGI server
alembic upgrade head

exec gunicorn \
  --bind "0.0.0.0:${APP_PORT:-5000}" \
  --workers "${GUNICORN_WORKERS:-1}" \
  --threads "${GUNICORN_THREADS:-4}" \
  --access-logfile - \
  --error-logfile - \
  "app:create_app()"
