# syntax=docker/dockerfile:1.7

# ---------------------------------------------------------------------------
# Rules engine: libengine.so, from ../engine (the context `engine` that
# docker-compose.yml adds). Same base, clang and Blood as
# engine/toolchain/Dockerfile, without what only the browser build needs. The
# Blood version is read from that file, so it is pinned in one place.
# ---------------------------------------------------------------------------
FROM ubuntu:24.04 AS libengine

RUN apt-get update -qq \
 && apt-get install -y -qq --no-install-recommends ca-certificates curl clang-18 lld-18 libc6-dev >/dev/null \
 && ln -s /usr/bin/clang-18 /usr/local/bin/clang
COPY --from=engine toolchain /toolchain
RUN version="$(sed -nE 's/.*--version ([0-9.]+).*/\1/p' /toolchain/Dockerfile)" \
 && test -n "$version" \
 && sh /toolchain/install.sh --version "$version" --root /opt/blood

WORKDIR /engine
# All sources: engine/.dockerignore leaves out the tests and the builds.
COPY --from=engine . .
# One folder per rules version. When version 2 exists, build version 1 from its
# Git tag in a stage like this one and copy it to /libraries/1.
RUN mkdir -p /libraries/1 \
 && BLOOD_CPU=generic /opt/blood/bin/blood build engine --release --emit cdylib -o /libraries/1/libengine.so \
 && cd /libraries/1 && sha256sum libengine.so > libengine.so.sha256 # the server checks it

# ---------------------------------------------------------------------------
# Stage 1 — build the virtualenv with uv.
# Dependencies are installed BEFORE the app code is copied, so editing app/
# reuses the cached dependency layer instead of reinstalling everything.
# ---------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS builder

# Pinned uv binary — no apt/pip bootstrap needed.
COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependency layer: only invalidated when the manifests change.
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# Application layer: changes here never rebuild the dependency layer.
COPY app ./app
COPY alembic.ini ./

# ---------------------------------------------------------------------------
# Stage 2 — runtime. Ships the venv + app only, no uv and no build cache.
# ---------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS runtime

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    ENGINE_LIBRARY_DIR=/app/libraries

# Read by uvicorn (WS-CONN-2). Also in Makefile, ../Makefile and tests/e2e/stack.py.
# The app answers a message over 4 KB itself; this only bounds what it must read.
ENV UVICORN_WS=app.modules.play.protocol:GameSocketProtocol \
    UVICORN_WS_PING_INTERVAL=10 \
    UVICORN_WS_PING_TIMEOUT=10 \
    UVICORN_WS_MAX_SIZE=65536

RUN useradd --create-home --uid 10001 app

WORKDIR /app
COPY --from=builder --chown=app:app /app /app
COPY --from=libengine /libraries /app/libraries

USER app
EXPOSE 9095

# SERVER_PROCESSES times uvicorn on one port. `exec` hands PID 1 to the supervisor, so
# SIGTERM stops them cleanly and SIGHUP replaces them one generation at a time.
# They run as a database user that is no superuser (app/database/server_role.py).
CMD ["sh", "-c", "alembic upgrade head && exec python -m app.database.server_role python -m app.modules.play.supervisor --host 0.0.0.0 --port 9095"]
