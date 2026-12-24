# Attackfold

A security testing platform that scans mobile apps, web apps, APIs, infrastructure
and AI systems. The landing page and Google sign-in are built.
Scanning is not built yet.

## Requirements

- [uv](https://docs.astral.sh/uv/) (installs Python 3.12)
- Node.js 22.13 or later
- Docker with Compose

## Settings

All settings come from one `.env` file at the repository root. It is never
committed. Set `POSTGRES_PASSWORD` before starting Postgres. `DATABASE_URL` and
`REDIS_URL` are used by the API and workers.

Run every command from the repository root unless it says otherwise.

| Service | Local port |
| --- | --- |
| Web | 4700 |
| API | 4701 |
| Postgres | 4702 |
| Redis | 4703 |

## Start everything

```sh
make dev
```

This starts Postgres and Redis, applies migrations, then runs the API, both
workers and the web app at `http://localhost:4700`. Ctrl+C stops them.
`make down` stops Postgres and Redis, and `make check` runs the tests and checks.

The sections below run each part on its own.

## Postgres and Redis

```sh
docker compose --env-file .env -f infra/docker-compose.yml up -d
docker compose --env-file .env -f infra/docker-compose.yml ps
docker compose --env-file .env -f infra/docker-compose.yml down
```

## Google sign-in

Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env`, from a Web
application client with this authorized redirect URI:

```text
http://localhost:4700/api/v1/auth/google/callback
```

Open the app at `http://localhost:4700`. Run the API and the web app together.

## Database

```sh
uv run alembic -c api/alembic.ini upgrade head
```

## API

```sh
uv sync
uv run python -m uvicorn app.main:app --app-dir api --reload --port 4701
curl http://127.0.0.1:4701/health
```

## Workers

Needs Redis. Run one worker per pool, each in its own terminal.

```sh
uv run celery -A workers.app worker -Q fast -n fast@%h
uv run celery -A workers.app worker -Q heavy -n heavy@%h
```

## Web

```sh
cd web
npm install
npm run dev
```

## Checks

```sh
uv run pytest
uv run mypy api workers shared scripts
uv run ruff check api workers shared scripts
uv run python scripts/generate_types.py
(cd web && npm test && npm run build)
```
