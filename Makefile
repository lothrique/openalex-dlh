.PHONY: lint format test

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
