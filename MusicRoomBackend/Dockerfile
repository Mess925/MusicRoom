# syntax=docker/dockerfile:1

FROM python:3.13-alpine AS base

# Dependencies live in their own virtualenv, so production can copy just that.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app

EXPOSE 8000


# uv and the runtime dependencies, cached until pyproject.toml / uv.lock change.
FROM base AS deps
COPY --from=ghcr.io/astral-sh/uv:0.9.9 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock* ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev


FROM deps AS development
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --all-groups
COPY src ./src
COPY test ./test
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/app/src"]


# Built from the clean base: no uv, no dev dependencies.
FROM base AS production
COPY --from=deps /opt/venv /opt/venv
COPY src ./src
# Migrations run from this image before each release.
COPY alembic.ini ./
COPY alembic ./alembic
RUN adduser -D -u 1000 app
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
