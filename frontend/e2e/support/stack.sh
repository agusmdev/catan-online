#!/usr/bin/env bash
# Starts one piece of the real e2e stack: `stack.sh build|db|openid|mail|backend|frontend`.
# `stack.sh prebuild` only makes the frontend build and keeps it.
#
# playwright.config.ts runs this through `webServer` and passes the settings
# from e2e/support/stack.ts as environment variables. Run the suite with
# `bun run test:e2e`; do not start this script by hand.
#
# Each piece stops when Playwright stops it (SIGTERM) and also when the
# Playwright runner process is gone (E2E_RUNNER_PID). A killed test run must not
# leave a container or a server on the e2e ports.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
frontend_dir="$(cd "$here/../.." && pwd)"
backend_dir="$(cd "$frontend_dir/../backend" && pwd)"

# Block while process $1 runs and the Playwright runner is alive.
# Returns the exit status of $1 when it stops by itself.
supervise() {
  local pid=$1
  while kill -0 "$pid" 2>/dev/null; do
    kill -0 "$E2E_RUNNER_PID" 2>/dev/null || return 0
    sleep 1 &
    wait $! # in the background, so a SIGTERM does not print "Terminated"
  done
  wait "$pid"
}

# On SIGTERM/SIGINT, exit through the EXIT trap, which does the cleanup.
trap 'exit 143' TERM INT

require() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "e2e: '$1' is required to $2, and it is not on the PATH." >&2
    exit 1
  }
}

db_is_ready() {
  # Over TCP inside the container: the image's first-boot init server listens
  # on the Unix socket only, so TCP answers only when the real server is up.
  docker exec "$E2E_DB_CONTAINER" pg_isready --quiet --host 127.0.0.1 --username app --dbname app \
    >/dev/null 2>&1
}

backend_port_is_open() {
  (exec 3<>"/dev/tcp/127.0.0.1/${E2E_BACKEND_PORT}") 2>/dev/null
}

start_db() {
  require docker "run the e2e Postgres container"
  # With E2E_REUSE=1 (never in CI), playwright.config.ts reuses an e2e backend
  # that is already running. That backend uses the running e2e database, so
  # keep it, and leave it to whoever started it.
  if [ -n "${E2E_REUSE:-}" ] && backend_port_is_open && db_is_ready; then
    echo "e2e db ready on 127.0.0.1:${E2E_DB_PORT} (reused)"
    docker wait "$E2E_DB_CONTAINER" >/dev/null &
    supervise $!
    return
  fi

  # A container with this name belongs to another test run (maybe from another
  # checkout) while the runner that started it is alive. Never remove it.
  local owner
  owner="$(docker inspect --format '{{ index .Config.Labels "e2e.runner-pid" }}' \
    "$E2E_DB_CONTAINER" 2>/dev/null || true)"
  if [ -n "$owner" ] && [ "$owner" != "$E2E_RUNNER_PID" ] && kill -0 "$owner" 2>/dev/null; then
    echo "e2e db: container $E2E_DB_CONTAINER is in use by another test run (pid $owner)." >&2
    echo "Wait for it to finish, or set E2E_DB_PORT, E2E_BACKEND_PORT and E2E_FRONTEND_PORT" >&2
    echo "to other free ports to run both at the same time." >&2
    exit 1
  fi

  remove_container() { docker rm -f "$E2E_DB_CONTAINER" >/dev/null 2>&1 || true; }
  remove_container # a container left by a run that was killed hard
  # Ports are random per run, so a container a killed run left behind has
  # another name. Remove this checkout's containers whose runner is gone. A
  # live pid that is not a Playwright process is a recycled pid: also gone.
  local stale pid
  for stale in $(docker ps -aq --filter "label=e2e.checkout=$frontend_dir"); do
    pid="$(docker inspect --format '{{ index .Config.Labels "e2e.runner-pid" }}' "$stale")"
    if ! ps -p "$pid" -o command= 2>/dev/null | grep -q playwright; then
      docker rm -f "$stale" >/dev/null 2>&1 || true
    fi
  done
  trap remove_container EXIT

  # tmpfs storage: every run starts with an empty database.
  # fsync and friends are off because the data is thrown away anyway.
  docker run --detach --rm --name "$E2E_DB_CONTAINER" \
    --label "e2e.runner-pid=$E2E_RUNNER_PID" --label "e2e.checkout=$frontend_dir" \
    --env POSTGRES_USER=app --env POSTGRES_PASSWORD=app --env POSTGRES_DB=app \
    --publish "127.0.0.1:${E2E_DB_PORT}:5432" \
    --tmpfs /var/lib/postgresql \
    "$E2E_DB_IMAGE" \
    -c fsync=off -c synchronous_commit=off -c full_page_writes=off >/dev/null

  for _ in $(seq 1 300); do
    if db_is_ready; then
      echo "e2e db ready on 127.0.0.1:${E2E_DB_PORT}"
      docker wait "$E2E_DB_CONTAINER" >/dev/null &
      supervise $!
      return
    fi
    sleep 0.2
  done
  echo "e2e db: Postgres did not become ready" >&2
  docker logs "$E2E_DB_CONTAINER" >&2 || true
  exit 1
}

start_backend() {
  require uv "run the backend (https://docs.astral.sh/uv/)"
  cd "$backend_dir"
  # Alembic logs every step; show that only when the migration fails.
  local migrate_log
  migrate_log="$(mktemp)"
  if ! uv run --frozen alembic upgrade head >"$migrate_log" 2>&1; then
    cat "$migrate_log" >&2
    rm -f "$migrate_log"
    echo "e2e backend: 'alembic upgrade head' failed (output above)." >&2
    exit 1
  fi
  rm -f "$migrate_log"
  # uvicorn closes a connection after 5 quiet seconds. A browser asks again on a new one, but
  # the specs' own client fails with "socket hang up" when it writes at that moment.
  uv run --frozen uvicorn --factory app.main:create_app --timeout-keep-alive 75 \
    --host 127.0.0.1 --port "$E2E_BACKEND_PORT" --log-level warning &
  server=$!
  trap 'kill -TERM "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
  supervise "$server"
}

# The OpenID server that the backend uses in place of Google.
start_openid() {
  require uv "run the OpenID server (https://docs.astral.sh/uv/)"
  cd "$backend_dir"
  uv run --frozen python -m tests.e2e.openid_server --port "$E2E_OPENID_PORT" \
    --client-id "$E2E_CLIENT_ID" --client-secret "$E2E_CLIENT_SECRET" \
    --redirect-uri "$E2E_REDIRECT_URI" &
  server=$!
  trap 'kill -TERM "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
  supervise "$server"
}

# The mail server that keeps every email of the run in a folder.
start_mail() {
  require uv "run the mail server (https://docs.astral.sh/uv/)"
  cd "$backend_dir"
  rm -rf "$E2E_MAIL_FOLDER"
  uv run --frozen python -m tests.e2e.mail_server --port "$E2E_MAIL_PORT" \
    --folder "$E2E_MAIL_FOLDER" &
  server=$!
  trap 'kill -TERM "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; rm -rf "$E2E_MAIL_FOLDER"' EXIT
  supervise "$server"
}

# The content of everything the production build reads: the app's files, its
# lockfile, the sources of the rules engine and the pin of its compiler, the env
# files and variables Vite reads, and the tools.
build_key() {
  local inputs=(. ':!e2e' ':!*.md' '../engine/*.blood' ':!../engine/*_tests.blood' ../engine/toolchain)
  {
    # A deleted file is still listed until it is staged, so skip what is missing.
    git ls-files -z --cached --others --exclude-standard -- "${inputs[@]}" |
      while IFS= read -r -d '' file; do [ ! -f "$file" ] || printf '%s\0' "$file"; done |
      LC_ALL=C sort -zu | xargs -0 git hash-object --no-filters -- | cat
    git ls-files --cached --others --exclude-standard -- "${inputs[@]}" | LC_ALL=C sort -u
    cat e2e/support/vite.config.ts e2e/support/stack.sh .env .env.* 2>/dev/null || true
    env | grep '^VITE_' | grep -v '^VITE_API_BASE_URL=' | LC_ALL=C sort || true
    node --version
  } | git hash-object --stdin
}

cache="${XDG_CACHE_HOME:-$HOME/.cache}/comarca-e2e"
placeholder=http://127.0.0.1:00000

vite_build() { # vite_build BACKEND_URL
  # The rules engine of this checkout. frontend/src/lib/engine/vite-plugin.ts reads this.
  export ENGINE_WASM="$E2E_BUILD_DIR/engine.wasm"
  src/lib/engine/build.sh "$ENGINE_WASM"
  src/lib/engine/build.sh "$E2E_BUILD_DIR/engine-local.wasm" local
  VITE_API_BASE_URL="$1" ./node_modules/.bin/vite build --config e2e/support/vite.config.ts
}

# Sets $kept to the build of this checkout in the cache, and makes it if needed.
#
# A build takes 20 to 50 s of one CPU, and most runs have the same frontend as an
# earlier one. So builds are kept in ~/.cache/comarca-e2e, by the content of what
# they were made from. The backend URL is part of a build, and its port differs in
# each run: the kept build has a placeholder port, and each run's own copy gets
# the real one. Both have 5 digits, because the server knows the size of its files.
keep_build() {
  kept="$cache/$(build_key)"
  if [ -d "$kept" ]; then
    touch "$kept"
    return
  fi
  vite_build "$placeholder"
  mkdir -p "$cache"
  cp -R "$E2E_BUILD_DIR/output" "$cache/new.$$"
  # Another run may have stored the same build first. Then keep that one.
  mv "$cache/new.$$" "$kept" 2>/dev/null || true
  rm -rf "$cache/new.$$" "$kept/new.$$"
  # Keep the 10 newest.
  ls -1t "$cache" | tail -n +11 | while read -r old; do rm -rf "${cache:?}/$old"; done
}

# Puts the production build for this run in $E2E_BUILD_DIR/output.
make_build() {
  local url="$VITE_API_BASE_URL"
  if [ "${#url}" != "${#placeholder}" ]; then
    # A port you chose with fewer digits: build for it, and do not keep the build.
    vite_build "$url"
    return
  fi
  keep_build
  rm -rf "$E2E_BUILD_DIR/output"
  cp -R "$kept" "$E2E_BUILD_DIR/output"
  local files
  files="$(grep -rlF "$placeholder" "$E2E_BUILD_DIR/output")" || {
    echo "the build does not contain the backend URL $placeholder"
    return 1
  }
  while IFS= read -r file; do
    PLACEHOLDER="$placeholder" URL="$url" perl -pi -e 's/\Q$ENV{PLACEHOLDER}\E/$ENV{URL}/g' "$file"
  done <<<"$files"
}

# `stack.sh prebuild`: make the kept build and print its folder. CI does this in one
# job and gives the folder to every shard.
prebuild() {
  cd "$frontend_dir"
  # Inside node_modules: the server bundle finds its packages from there.
  E2E_BUILD_DIR="$frontend_dir/node_modules/.e2e-prebuild"
  mkdir -p "$E2E_BUILD_DIR"
  export E2E_BUILD_DIR E2E_RUNNER_PID=$$
  trap 'rm -rf "$E2E_BUILD_DIR"' EXIT
  keep_build >&2
  echo "$kept"
}

# Makes the build while the database and the backend start: Playwright waits
# for this piece only until it prints its first line. start_frontend waits for
# the result, the file "status".
start_build() {
  cd "$frontend_dir"
  # Remove the builds of runs that were killed hard. A live pid that is not a
  # Playwright process is a recycled pid: also gone.
  local old
  for old in node_modules/.e2e/*/; do
    if ! ps -p "$(basename "$old")" -o command= 2>/dev/null | grep -q playwright; then
      rm -rf "$old"
    fi
  done
  mkdir -p "$E2E_BUILD_DIR"
  trap 'kill "${build:-}" 2>/dev/null || true; rm -rf "$E2E_BUILD_DIR"' EXIT
  echo "e2e build started"
  # In the background, so a SIGTERM stops the wait at once. In its own shell,
  # because "set -e" does not work in a function whose status is checked.
  bash "${BASH_SOURCE[0]}" make-build >"$E2E_BUILD_DIR/log" 2>&1 &
  build=$!
  local status=0
  wait "$build" || status=$?
  echo "$status" >"$E2E_BUILD_DIR/status.new"
  mv "$E2E_BUILD_DIR/status.new" "$E2E_BUILD_DIR/status"
  # Stay alive until the run ends, then remove the build.
  supervise "$E2E_RUNNER_PID" 2>/dev/null || true
}

start_frontend() {
  cd "$frontend_dir"
  require bun "run the frontend server (https://bun.sh/)"
  until [ -f "$E2E_BUILD_DIR/status" ]; do
    kill -0 "$E2E_RUNNER_PID" 2>/dev/null || exit 1
    sleep 0.1
  done
  if [ "$(cat "$E2E_BUILD_DIR/status")" != 0 ]; then
    cat "$E2E_BUILD_DIR/log" >&2
    echo "e2e frontend: the production build failed (output above)." >&2
    exit 1
  fi
  # The command of the Dockerfile.
  NODE_ENV=production HOST=127.0.0.1 PORT="$E2E_FRONTEND_PORT" ENVIRONMENT="${ENVIRONMENT:-test}" \
    bun run "$E2E_BUILD_DIR/output/server/index.mjs" &
  server=$!
  # It has nothing to save, and bun can stay for ever after SIGTERM closed its server.
  trap 'kill -KILL "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
  supervise "$server"
}

case "${1:-}" in
  build) start_build ;;
  prebuild) prebuild ;;
  make-build) cd "$frontend_dir" && make_build ;;
  db) start_db ;;
  openid) start_openid ;;
  mail) start_mail ;;
  backend) start_backend ;;
  frontend) start_frontend ;;
  *)
    echo "usage: $0 prebuild|build|db|openid|mail|backend|frontend" >&2
    exit 2
    ;;
esac
