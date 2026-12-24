"""
Pull works from the OpenAlex API into gzipped JSON pages under data/raw/works/ (git-ignored).
Run inside the spark container as the host user: make pull-works LIMIT=10000

Safe to re-run: state.json remembers the cursor of each topic batch, so a run resumes where the last
one stopped. LIMIT is the total number of works wanted in data/raw/works, so repeating the same
command pulls nothing more, and a bigger LIMIT continues from the cursors.
"""

import argparse
import gzip
import json
import math
import os
from config import ExtractionConfig, load_config
from datetime import UTC, datetime
from openalex import COST_PER_LIST_REQUEST, APIError, OpenAlexClient, works_filter
from pathlib import Path
from typing import Any

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "works"
PAGE_SIZE = 100
APPROVAL_LIMIT = 10_000  # CLAUDE.local.md: above this the owner approves works, requests and cost
PROGRESS_EVERY = 50  # pages
# Nested fields (authorships, funders, awards, primary_topic) are kept whole: later steps derive
# authors, institutions and awards from them. abstract_inverted_index is left out on purpose.
SELECT = (
    "id,doi,display_name,publication_year,publication_date,cited_by_count,primary_topic,"
    "authorships,awards,is_authors_truncated,funders,referenced_works"
)

State = dict[str, Any]


def write_atomic(path: Path, content: bytes) -> None:
    """Write to a temporary file, then rename: a crash never leaves a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(content)
    os.replace(temporary, path)


def new_state(config: ExtractionConfig) -> State:
    """One entry per topic batch. The filter is stored to notice when the config has changed."""
    return {
        "batches": [
            {
                "filter": works_filter(config, batch),
                "cursor": "*",  # the API's cursor for the first page
                "pages": 0,
                "works": 0,
                "done": False,
            }
            for batch in config.topic_batches()
        ]
    }


def load_state(config: ExtractionConfig, raw_dir: Path = RAW_DIR) -> State:
    path = raw_dir / "state.json"
    if not path.exists():
        return new_state(config)
    state = json.loads(path.read_text())
    saved = [batch["filter"] for batch in state["batches"]]
    wanted = [batch["filter"] for batch in new_state(config)["batches"]]
    if saved != wanted:
        raise APIError(f"extraction_config.yml changed since the last pull: delete {raw_dir} first")
    return state


def save_state(state: State, raw_dir: Path = RAW_DIR) -> None:
    write_atomic(raw_dir / "state.json", json.dumps(state, indent=2).encode())


def total_works(state: State) -> int:
    return sum(batch["works"] for batch in state["batches"])


def pull(client: OpenAlexClient, limit: int, raw_dir: Path = RAW_DIR) -> State:
    """Pull whole pages until `limit` works are on disk or every batch is finished."""
    state = load_state(client.config, raw_dir)
    pages_this_run = 0
    for index, batch in enumerate(state["batches"]):
        while not batch["done"] and total_works(state) < limit:
            page = client.get(
                "/works",
                {
                    "filter": batch["filter"],
                    "per_page": PAGE_SIZE,
                    "select": SELECT,
                    "cursor": batch["cursor"],
                },
            )
            works = page["results"]
            if works:
                name = f"batch_{index}/page_{batch['pages']:06d}.json.gz"
                write_atomic(raw_dir / name, gzip.compress(json.dumps(page).encode()))
                batch["pages"] += 1
                batch["works"] += len(works)
            batch["cursor"] = page["meta"]["next_cursor"]
            batch["done"] = not works or batch["cursor"] is None
            # State after the page: a crash in between rewrites the same page file, no duplicate
            save_state(state, raw_dir)
            pages_this_run += 1
            if pages_this_run % PROGRESS_EVERY == 0:
                print(f"{total_works(state)} works on disk after {pages_this_run} pages")
    return state


def log_cost(client: OpenAlexClient, state: State, raw_dir: Path = RAW_DIR) -> None:
    """One line per run. No URLs, only numbers."""
    entry = {
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
        "requests": client.requests,
        "cost": round(client.cost, 4),
        "works_on_disk": total_works(state),
    }
    raw_dir.mkdir(parents=True, exist_ok=True)
    with (raw_dir / "cost_log.jsonl").open("a") as log:
        log.write(json.dumps(entry) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--limit", type=int, default=APPROVAL_LIMIT, help="works wanted in total")
    parser.add_argument(
        "--approved", action="store_true", help=f"the owner approved a pull over {APPROVAL_LIMIT}"
    )
    args = parser.parse_args()

    config = load_config()
    limit = min(args.limit, config.max_works)
    if limit > APPROVAL_LIMIT and not args.approved:
        raise SystemExit(
            f"{limit} works is over {APPROVAL_LIMIT}: state works, requests and cost to the owner, "
            "then add APPROVED=1 once they approve"
        )

    client = OpenAlexClient(config)
    state = load_state(config)
    all_done = all(batch["done"] for batch in state["batches"])
    missing = 0 if all_done else max(limit - total_works(state), 0)
    requests = math.ceil(missing / PAGE_SIZE)
    print(f"corpus={config.corpus}, limit {limit} works, {total_works(state)} already on disk")
    print(f"up to {requests} requests, about ${requests * COST_PER_LIST_REQUEST:.4f}")

    try:
        state = pull(client, limit)
    except APIError as error:
        print(f"stopped: {error}")
        raise SystemExit(1) from None
    finally:
        if client.requests:
            log_cost(client, load_state(config))

    done = sum(batch["done"] for batch in state["batches"])
    print(f"{total_works(state)} works on disk, {done}/{len(state['batches'])} batches finished")
    print(f"this run: {client.requests} requests, about ${client.cost:.4f}")


if __name__ == "__main__":
    main()
