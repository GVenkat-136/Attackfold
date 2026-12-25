#!/usr/bin/env bash
# Starts the whole app for local development. Run it with: make dev
set -euo pipefail
cd "$(dirname "$0")/.."

fail() { echo "make dev: $1" >&2; exit 1; }

[ -f .env ] || fail ".env is missing at the repository root."
docker info >/dev/null 2>&1 || fail "Docker is not running. Start Docker Desktop and try again."
for port in 4700 4701; do
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    fail "port $port is in use. Stop the server that holds it: lsof -nP -iTCP:$port -sTCP:LISTEN"
  fi
done

docker compose --env-file .env -f infra/docker-compose.yml up -d --wait
uv sync --quiet
# The sandbox images. Cached after the first build.
bash scripts/images.sh
[ -d web/node_modules ] || (cd web && npm ci)
uv run alembic -c api/alembic.ini upgrade head

pids=()
stop() {
  trap - EXIT INT TERM
  echo
  echo "Stopping the API, workers and web app..."
  kill "${pids[@]}" 2>/dev/null || true
  wait 2>/dev/null || true
  echo "Stopped. Postgres and Redis are still running; 'make down' stops them."
}
trap stop EXIT
trap 'exit 0' INT TERM

.venv/bin/python -m uvicorn app.main:app --app-dir api --reload --reload-dir api --reload-dir shared --port 4701 &
pids+=($!)
for queue in fast heavy; do
  .venv/bin/celery -A workers.app worker -Q "$queue" -n "$queue@%h" --concurrency 2 --loglevel info &
  pids+=($!)
done
(cd web && exec node_modules/.bin/vite) &
pids+=($!)

# If any one of them stops, stop the rest so the failure is noticed.
while true; do
  for pid in "${pids[@]}"; do
    kill -0 "$pid" 2>/dev/null || fail "a service stopped. See the messages above."
  done
  sleep 2
done
