.PHONY: lint format test trino

# Same checks as CI (.github/workflows/ci.yml)
lint:
	uv run ruff check .
	uv run ruff format --check .

# Apply Ruff fixes and formatting locally
format:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest

# Open the Trino SQL shell (the stack must be running)
trino:
	docker compose exec trino trino --catalog iceberg
