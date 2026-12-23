# syntax=docker/dockerfile:1

# Builder and runtime must use the same Python image: the virtual environment
# links to the interpreter at /usr/local/bin/python.
ARG PYTHON_IMAGE=python:3.13.18-slim-trixie

# --- Build stage: install dependencies with uv -------------------------------
FROM ${PYTHON_IMAGE} AS builder

COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /bin/uv

# Compile bytecode for faster startup; copy instead of hardlink (cache is a mount);
# use the Python from the image instead of downloading one.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# 1) Dependencies only. This layer stays cached as long as uv.lock and
#    pyproject.toml do not change – code changes do not trigger a reinstall.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# 2) The project itself. --no-editable puts the package into the venv,
#    so the runtime stage needs nothing but .venv.
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# --- Runtime stage: no uv, no source tree, no dev tools ----------------------
FROM ${PYTHON_IMAGE}

# Links the package in the registry to this repository.
LABEL org.opencontainers.image.source=https://github.com/jana-ja/QuestBoard

RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY --from=builder --chown=app:app /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER app

EXPOSE 8000

# 0.0.0.0: listen on all interfaces of the container. Uvicorn's default 127.0.0.1
# would only be reachable from inside the container itself.
CMD ["uvicorn", "--factory", "quest_board.main:create_app", "--host", "0.0.0.0", "--port", "8000"]
