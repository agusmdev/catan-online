# syntax=docker/dockerfile:1.7

# ---------------------------------------------------------------------------
# Stage 1 — install node_modules from the committed bun.lock.
# The project is a bun project; `npm install` cannot resolve
# this dependency tree and has no lockfile to work from.
# ---------------------------------------------------------------------------
FROM oven/bun:1.3.14-slim AS deps

WORKDIR /app

# Dependency layer: only invalidated when the manifests change.
COPY package.json bun.lock ./
RUN --mount=type=cache,target=/root/.bun/install/cache,sharing=locked \
    bun install --frozen-lockfile --ignore-scripts

# ---------------------------------------------------------------------------
# Stage 2 — build the rules engine from ../engine, the build context "engine":
#   docker build --build-context engine=../engine .     (Compose passes it)
# The first three steps are those of backend/Dockerfile, so both images share
# their cache. Blood's version comes from engine/toolchain/Dockerfile.
# ---------------------------------------------------------------------------
FROM ubuntu:24.04 AS engine-build

RUN apt-get update -qq \
 && apt-get install -y -qq --no-install-recommends ca-certificates curl clang-18 lld-18 libc6-dev >/dev/null \
 && ln -s /usr/bin/clang-18 /usr/local/bin/clang
COPY --from=engine toolchain /toolchain
RUN version="$(sed -nE 's/.*--version ([0-9.]+).*/\1/p' /toolchain/Dockerfile)" \
 && test -n "$version" \
 && sh /toolchain/install.sh --version "$version" --root /opt/blood
RUN ln -s /usr/bin/wasm-ld-18 /usr/local/bin/wasm-ld

# All sources: engine/.dockerignore leaves out the tests and the builds.
COPY --from=engine . /engine/
COPY src/lib/engine/build.sh /build.sh
RUN PATH="/opt/blood/bin:$PATH" ENGINE_DIR=/engine sh -c 'bash /build.sh /engine.wasm && bash /build.sh /engine-local.wasm local'

# ---------------------------------------------------------------------------
# Stage 3 — build the Nitro server bundle.
# ---------------------------------------------------------------------------
FROM oven/bun:1.3.14-slim AS builder

WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
COPY --from=engine-build /engine.wasm /engine-local.wasm /

ARG VITE_API_BASE_URL=http://localhost:9095
ARG VITE_APP_NAME=Catan
ARG VITE_SOURCE_URL=https://github.com/agusmdev/catan-online
ENV ENGINE_WASM=/engine.wasm \
    VITE_API_BASE_URL=$VITE_API_BASE_URL \
    VITE_APP_NAME=$VITE_APP_NAME \
    VITE_SOURCE_URL=$VITE_SOURCE_URL \
    NODE_ENV=production

RUN bun run build

# ---------------------------------------------------------------------------
# Stage 4 — runtime. Only the self-contained .output bundle ships.
# Nitro emits a Bun server entry when it builds under Bun, so the runtime is
# Bun too — which also means no second base image to pull.
# ---------------------------------------------------------------------------
FROM oven/bun:1.3.14-slim AS runtime

ENV NODE_ENV=production \
    HOST=0.0.0.0 \
    PORT=3000

WORKDIR /app
COPY --from=builder --chown=bun:bun /app/.output ./.output

USER bun
EXPOSE 3000

CMD ["bun", "run", ".output/server/index.mjs"]
