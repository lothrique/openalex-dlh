.PHONY: up down check size load-reference confirm-filter count-works pull-works load-works clean-raw dbt-build lint format test test-spark trino

# Start the stack, wait until it is healthy, then show its memory use
up:
	docker compose up -d --build --wait
	docker stats --no-stream $$(docker compose ps -q)

# Stop and remove the containers. Data stays in the volumes.
down:
	docker compose down

# Iceberg smoke test: Spark writes, Trino reads and writes, Spark verifies (the stack must be running)
check:
	docker compose exec -T spark spark-submit extraction/smoke_check.py write
	docker compose exec -T trino trino < trino/check.sql
	docker compose exec -T spark spark-submit extraction/smoke_check.py verify

# Bytes per schema and bucket total against 10 GB; fails above 8 GB (the stack must be running)
size:
	docker compose exec -T seaweedfs sh < docker/seaweedfs/size.sh

# Load topics, subfields, fields and countries from the OpenAlex snapshot into bronze (safe to re-run)
load-reference:
	docker compose exec -T spark spark-submit extraction/load_reference.py

# Check the works filter on one page (1 API request, about $0.0001)
confirm-filter:
	docker compose exec -T spark python extraction/confirm_filter.py

# Count works per topic and year to pick the start date (one API request per topic, about $0.0024)
count-works:
	docker compose exec -T spark python extraction/count_works.py

# Pull works into data/raw/works as the host user, up to LIMIT works in total (about $0.0001 per 100).
# Resumes from state.json. Over 10000 works also needs APPROVED=1, after the owner approves the cost.
LIMIT ?= 10000
pull-works:
	docker compose exec -T --user "$$(id -u):$$(id -g)" spark python extraction/pull_works.py \
		--limit $(LIMIT) $(if $(APPROVED),--approved)

# Load the pulled pages into bronze.works (safe to re-run), then show the bucket size
load-works:
	docker compose exec -T spark spark-submit extraction/load_works.py
	$(MAKE) size

# Delete the staged pages once they are loaded. state.json and cost_log.jsonl stay, so a pull resumes.
clean-raw:
	find data/raw/works -name 'page_*.json.gz' -delete
	find data/raw/works -mindepth 1 -type d -empty -delete

# Build and test the dbt models in Trino, from the host (safe to re-run), then show the bucket size
dbt-build:
	uv run --group dbt dbt build --project-dir dbt --profiles-dir dbt
	$(MAKE) size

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

# The tests in tests/spark need PySpark, so they run inside the spark container (CI skips them)
test-spark:
	docker compose exec -T spark python -m pytest -p no:cacheprovider tests/spark

# Open the Trino SQL shell (the stack must be running)
trino:
	docker compose exec trino trino --catalog iceberg
