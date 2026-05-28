# syntax=docker/dockerfile:1.7
FROM python:3.12-slim

# OCI labels
LABEL org.opencontainers.image.authors="devops"
LABEL org.opencontainers.image.description="Secure base container template for internal FelixPago services"
LABEL org.opencontainers.image.base.name="python:3.12-slim"

# Runtime env
ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    POETRY_HOME=/opt/poetry \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1 \
    NEW_RELIC_CONFIG_FILE=/app/newrelic.ini \
    PATH="/opt/poetry/bin:$PATH"

WORKDIR /app

# System dependencies
RUN set -eux; \
    apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates curl bash tzdata && \
    rm -rf /var/lib/apt/lists/*

# Install Poetry - separate layer for better caching
RUN curl -sSL https://install.python-poetry.org | python3 - --version 2.1.4

# ---- Python dependencies ----
# Copy only dependency files first
COPY pyproject.toml poetry.lock* ./

# Install dependencies in isolated layer
RUN set -eux; \
    apt-get update && \
    apt-get install -y --no-install-recommends build-essential libffi-dev libssl-dev && \
    poetry install --only main --no-interaction --no-ansi && \
    apt-get purge -y --auto-remove build-essential libffi-dev libssl-dev && \
    rm -rf /var/lib/apt/lists/*

# Application source code and New Relic agent config
COPY src ./src
COPY newrelic.ini ./newrelic.ini

# User setup
RUN groupadd --system app && useradd --system --gid app --home-dir /home/app --create-home appuser && \
    chown -R appuser:app /app
USER appuser

# Port setup
EXPOSE 8000
VOLUME ["/tmp"]

CMD ["newrelic-admin", "run-program", "uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000", "--worker-class", "uvicorn.workers.UvicornWorker"]
