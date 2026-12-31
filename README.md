# OpenAlex lakehouse

A data lakehouse that runs entirely on one machine with Docker Compose. It pulls research works
from [OpenAlex](https://openalex.org), loads them into Apache Iceberg tables with PySpark, and
models them into silver and gold layers with dbt on Trino.

The current slice is **876,095 works** published since 2017-01-01 whose primary topic is one of 24
topics in Physics and Astronomy (pulled in December 2026). The whole lakehouse takes 0.81 GB.

## Architecture

```mermaid
flowchart LR
    subgraph lake["Iceberg tables: data in SeaweedFS, catalog in Lakekeeper"]
        bronze[(bronze)] -->|dbt on Trino| silver[(silver)]
        silver -->|dbt on Trino| gold[(gold)]
    end
    api[OpenAlex API] -->|Python client| raw["Gzipped JSON pages in data/raw"]
    raw -->|PySpark| bronze
    snapshot[OpenAlex snapshot] -->|PySpark| bronze
```

| Part | Tool | Version |
|---|---|---|
| Object storage (S3 API) | SeaweedFS | 4.56 |
| Table format | Apache Iceberg, format version 2 | 1.12.0 (Spark runtime) |
| Catalog (Iceberg REST) | Lakekeeper, with its metadata in Postgres 17.12 | 0.15.1 |
| Extract and load | Python 3.12, PySpark in local mode | 4.1.4 |
| Query engine | Trino | 484 |
| Modeling | dbt-trino | 1.12.0 |
| Quality | Ruff, pytest, GitHub Actions | |

## Data layers

**Bronze** is written by Spark and keeps the source structure: `works` with its nested fields, plus
the reference tables `institutions`, `funders`, `topics`, `subfields`, `fields` and `countries`.

**Silver** is typed, with one row per thing:
- `works`, `work_authorships`, `authorship_institutions`, `work_funders`, `work_awards`
- `dim_authors`, `dim_awards`, `dim_institutions`, `dim_funders`, `dim_topics`, `dim_countries`

**Gold** answers questions:

| Table | One row per |
|---|---|
| `works_per_topic_year` | topic and publication year |
| `authors_per_work_by_year` | publication year |
| `top_authors` | author (the 100 with the most works) |
| `collaboration_pairs` | author pair with at least 3 shared works of at most 10 authors |
| `output_by_country` | country and publication year |
| `output_by_institution` | institution and publication year |
| `top_funders` | funder, ranked by works |

## Requirements

- Linux or WSL2, with Docker and Docker Compose
- `make` and [uv](https://docs.astral.sh/uv/)
- About 10 GB of memory available to Docker (Trino is capped at 4 GB, the Spark driver uses 4 GB)
- A free OpenAlex API key

## Quick start

This loads a 100-work sample, which costs one API request (about $0.0001).

```bash
git clone https://github.com/lothrique/openalex-dlh.git
cd openalex-dlh
cp .env.example .env          # replace every change-me and add your OPENALEX_API_KEY
mkdir -p data                 # do this first, or Docker creates the folder as root

make up                       # build, start and wait until healthy
make check                    # Spark and Trino write and read one Iceberg table
make load-reference           # reference tables from the OpenAlex snapshot (free download)
make pull-works LIMIT=100     # works from the API into data/raw
make load-works               # MERGE them into bronze.works
make clean-raw                # delete the loaded pages
make dbt-build                # build and test silver and gold
```

`dbt build` may end with warnings: some institution and funder ids are newer than the OpenAlex
snapshot, and a test reports how many.

Then query the results:

```bash
make trino
```

```sql
SELECT funder_name, works_count
FROM gold.top_funders
ORDER BY funder_rank
LIMIT 10;
```

`make down` stops the stack and keeps the data.

## Loading the full slice

Topics, start date and limits live in [`extraction_config.yml`](extraction_config.yml) and nowhere
else.

- The full pull is about 8,800 requests (about $0.88). A free key allows $1 per day.
- `LIMIT` is the total number of works wanted, so a higher value continues where the last pull
  stopped. The default is 10,000, and going above it needs `APPROVED=1` to confirm the cost.
- Work in chunks of about 100,000 works to keep disk use and Spark memory low:

```bash
make pull-works LIMIT=100000 APPROVED=1
make load-works
make clean-raw
make pull-works LIMIT=200000 APPROVED=1    # and so on
```

## Commands

| Command | What it does |
|---|---|
| `make up`, `make down` | start or stop the stack |
| `make check` | Iceberg round trip between Spark and Trino |
| `make count-works` | works per topic and year for the config (about $0.0024) |
| `make load-reference` | load the reference tables into bronze |
| `make pull-works LIMIT=N` | pull works from the API, resumable |
| `make load-works` | load the pulled pages into `bronze.works` |
| `make clean-raw` | delete loaded pages, keep the pull state |
| `make dbt-build` | build and test silver and gold |
| `make size` | bytes per schema against a 10 GB budget |
| `make trino` | SQL shell |
| `make lint`, `make test` | the same checks as CI |
| `make test-spark` | PySpark tests, inside the Spark container |

## Design decisions

- **Raw pages first, then Spark.** Pulling costs money and can stop halfway, loading is free to
  repeat. A failed load is fixed and re-run without new API requests.
- **Every run is safe to repeat.** The pull resumes from a saved cursor, and the load is a `MERGE`
  on the work id.
- **One incremental model.** `silver.works` merges only rows stamped by a newer load
  (`loaded_at`). The other models are rebuilt in full, which is simpler and fast enough here.
- **Dimensions never lose a fact.** They hold every id the works use. An id newer than the
  reference snapshot keeps the name from the works and is marked `from_snapshot = false`.
- **Storage stays small.** Old Iceberg snapshots are expired after loads, so `make size` shows what
  the data really takes.

## Reading the results

- **2026 is inflated.** It has 237,471 works against 94,598 for 2025. Zenodo uploads alone account
  for 108,250 of them.
- **`top_authors` is not a ranking of researchers.** It is led by accounts with over 1,000 Zenodo
  uploads and by automated astronomy reports.
- **Countries and institutions are slightly undercounted** (1.2% and 1.5% of work pairs), because
  authors without an id are not in silver.
- **Counts describe this slice only,** not all of OpenAlex.

More on the source fields and their quirks: [`docs/OPENALEX_SCHEMA.md`](docs/OPENALEX_SCHEMA.md).

## Tests

`make lint` and `make test` run Ruff and the unit tests, and GitHub Actions runs the same on every
pull request. The PySpark tests (`make test-spark`) and the dbt tests (`make dbt-build`) need the
running stack and are not part of CI.

## Repository layout

```text
openalex-dlh/
├── docker-compose.yml          # the stack
├── Makefile                    # all the commands
├── extraction_config.yml       # topics, start date and limits
├── .env.example                # variables to copy into .env
├── pyproject.toml              # dependencies, Ruff and pytest settings
├── extraction/                 # API client, pull, Spark load jobs, schema and filter rules
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml            # Trino connection, from env vars
│   ├── models/
│   │   ├── sources.yml         # bronze, declared as a source
│   │   ├── silver/             # typed tables and dimensions
│   │   └── gold/               # tables that answer questions
│   ├── macros/                 # schema naming, id shortening
│   └── tests/                  # custom dbt tests
├── docker/
│   ├── init/                   # creates the bucket and the warehouse
│   ├── postgres/               # creates the databases
│   ├── seaweedfs/              # the script behind `make size`
│   └── spark/                  # Spark image and settings
├── trino/                      # catalog, memory settings, check SQL
├── tests/                      # unit tests
│   └── spark/                  # PySpark tests, run in the container
├── docs/
│   └── OPENALEX_SCHEMA.md      # source fields and their quirks
├── .github/workflows/          # CI
└── data/                       # pulled API pages (git-ignored)
```

## Data source

Data comes from [OpenAlex](https://openalex.org), released under
[CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## Work in progress

Done: the stack, the reference tables, the extraction, and the silver and gold models.

Next:
- **Authorship proof.** Check a sample of works and authors against the API and report a match rate
  with its error bound (`make verify-authorship`, not there yet).
- **Orchestration.** An Airflow DAG for new works, periodic full re-pulls, the dbt build, quality
  checks and a size gate.
- **Maintenance.** Compaction, orphan file removal and a partitioning demo.

Known gaps:
- A setup from empty volumes was tested with the 100-work sample, not with a full load.
- Works that leave the slice are never deleted from bronze.
