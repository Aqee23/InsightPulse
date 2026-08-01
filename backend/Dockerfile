# syntax=docker/dockerfile:1
# ── InsightPulse backend: FastAPI served by uvicorn ─────────────────────────
# Pinned to 3.10-slim to match the tested runtime (dev/CI run Python 3.10).
FROM python:3.10-slim

# No .pyc files; unbuffered stdout so container logs stream in real time.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first so this layer is cached unless requirements change.
# psycopg[binary] and bcrypt ship manylinux wheels, so no apt build tools needed.
COPY requirements.txt ./
RUN pip install -r requirements.txt

# Application code + migrations.
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./
COPY docker-entrypoint.sh ./

# Normalize line endings (in case of CRLF from a Windows checkout), make the
# entrypoint executable, and run as a non-root user.
RUN sed -i 's/\r$//' docker-entrypoint.sh \
    && chmod +x docker-entrypoint.sh \
    && adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8010

ENTRYPOINT ["./docker-entrypoint.sh"]
