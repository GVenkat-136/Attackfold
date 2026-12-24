COMPOSE = docker compose --env-file .env -f infra/docker-compose.yml

.PHONY: dev down check

# Everything for local development. Ctrl+C stops it.
dev:
	@bash scripts/dev.sh

# Stops Postgres and Redis. The database volume is kept.
down:
	$(COMPOSE) down

check:
	uv run ruff check api workers shared scripts
	uv run mypy api workers shared scripts
	uv run pytest -q
	cd web && npm test && npm run build
