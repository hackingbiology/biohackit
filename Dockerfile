# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html

# The whole application in one image (x04 e2): the exported user interface and
# `biohackit serve` on SQLite. Build context: the repository root.
# All data (database file, uploads, generated secret key) lives in /data.

# --- Stage 1: static export of the user interface ---------------------------
FROM node:20-slim AS frontend
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable
# pnpm version comes from "packageManager" in package.json; the build-script
# policy (pnpm.onlyBuiltDependencies) lives in package.json too.

WORKDIR /app/frontend
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN --mount=type=cache,id=pnpm,target=/pnpm/store \
    pnpm install --frozen-lockfile
COPY frontend ./
ENV BIOHACKIT_STATIC_EXPORT=1
ENV NOINDEX=1
# Empty on purpose: the browser calls the API on the origin that served the page.
# Without it the code falls back to http://localhost:8000 (frontend/src/lib/api.ts).
ENV NEXT_PUBLIC_API_URL=""
RUN pnpm build

# --- Stage 2: the one process ------------------------------------------------
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app/backend

# Install dependencies first (cached layer)
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY backend ./
COPY --from=frontend /app/frontend/out /app/frontend
# What `manage.py load_demo` reads (x05 b3b): the invented personas, a draft and their check,
# at the places backend/demo/load.py looks for them. Nothing else of data/ or tools/.
COPY data/demo/personas.json /app/data/demo/
COPY data/demo/drafts.json /app/data/demo/
COPY tools/demo/check_dataset.py /app/tools/demo/

ENV PATH="/app/backend/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV BIOHACKIT_FRONTEND_DIR=/app/frontend
ENV BIOHACKIT_DATA_DIR=/data
ENV PRIVATE_MEDIA_ROOT=/data/private_media

# Styles of the Django admin (/static/). The key is a placeholder for this one
# build step only: collectstatic signs nothing and the image keeps no key.
RUN SECRET_KEY=collectstatic-build-step BIOHACKIT_DATA_DIR=/tmp/collectstatic \
    python manage.py collectstatic --noinput

VOLUME /data
EXPOSE 8000
# Ctrl+C for `biohackit serve`: it stops its background jobs, then exits.
STOPSIGNAL SIGINT

CMD ["python", "-m", "biohackit.cli", "serve", "--host", "0.0.0.0", "--port", "8000", "--no-browser"]
