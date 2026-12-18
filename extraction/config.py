"""Read extraction_config.yml, the one place that decides which works are pulled."""

import re
import yaml
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[1] / "extraction_config.yml"

REQUIRED_KEYS = {"topics", "start_date", "corpus", "authors_cap", "max_works", "batch_size"}
CORPORA = ("core", "expansion", "all")
TOPIC_ID = re.compile(r"^T\d+$")
MAX_AUTHORS_CAP = 100
MAX_BATCH_SIZE = 10


@dataclass(frozen=True)
class ExtractionConfig:
    topics: tuple[str, ...]
    start_date: date
    corpus: str
    authors_cap: int
    max_works: int
    batch_size: int

    @property
    def authors_count_filter(self) -> str:
        """The API filter for the author cap: fewer authors than cap + 1."""
        return f"authors_count:<{self.authors_cap + 1}"

    def topic_batches(self) -> list[tuple[str, ...]]:
        """Split the topic ids into groups of at most batch_size, in config order."""
        size = self.batch_size
        return [self.topics[start : start + size] for start in range(0, len(self.topics), size)]


def parse_config(raw: dict[str, Any]) -> ExtractionConfig:
    """Check every value and return the config. Raises ValueError with the reason."""
    missing = REQUIRED_KEYS - set(raw)
    if missing:
        raise ValueError(f"extraction_config.yml is missing: {sorted(missing)}")

    topics = tuple(raw["topics"])
    bad_topics = [topic for topic in topics if not TOPIC_ID.match(str(topic))]
    if not topics or bad_topics:
        raise ValueError(f"topics must be ids like T10025, got: {bad_topics or 'an empty list'}")
    if len(set(topics)) != len(topics):
        raise ValueError("topics contains the same id twice")

    start_date = raw["start_date"]
    if not isinstance(start_date, date):
        start_date = date.fromisoformat(str(start_date))

    if raw["corpus"] not in CORPORA:
        raise ValueError(f"corpus must be one of {CORPORA}, got {raw['corpus']!r}")
    if not 1 <= raw["authors_cap"] <= MAX_AUTHORS_CAP:
        raise ValueError(f"authors_cap must be 1 to {MAX_AUTHORS_CAP}, got {raw['authors_cap']}")
    if raw["max_works"] < 1:
        raise ValueError(f"max_works must be positive, got {raw['max_works']}")
    if not 1 <= raw["batch_size"] <= MAX_BATCH_SIZE:
        raise ValueError(f"batch_size must be 1 to {MAX_BATCH_SIZE}, got {raw['batch_size']}")

    return ExtractionConfig(
        topics=topics,
        start_date=start_date,
        corpus=raw["corpus"],
        authors_cap=raw["authors_cap"],
        max_works=raw["max_works"],
        batch_size=raw["batch_size"],
    )


def load_config(path: Path = CONFIG_PATH) -> ExtractionConfig:
    return parse_config(yaml.safe_load(path.read_text()))
