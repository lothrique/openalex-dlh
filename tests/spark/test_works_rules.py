"""The rules, the failure report, deduplication and reading the raw pages."""

import gzip
import json
from config import ExtractionConfig
from datetime import date
from pathlib import Path
from pyspark.sql import SparkSession
from typing import Any
from works_rules import apply_rules, count_failures, deduplicate, read_pages
from works_schema import WORK

CONFIG = ExtractionConfig(
    topics=("T1", "T2"),
    start_date=date(2022, 1, 1),
    corpus="core",
    authors_cap=100,
    max_works=1000,
    batch_size=10,
)


def work(**changes: Any) -> dict[str, Any]:
    """A work that passes every rule. A test changes the one field it is about."""
    good = {
        "id": "https://openalex.org/W1",
        "primary_topic": {"id": "https://openalex.org/T1"},
        "publication_date": "2022-06-15",
        "is_authors_truncated": False,
        "authorships": [{"raw_author_name": "A"}],
    }
    return {**good, **changes}


def kept_ids(spark: SparkSession, works: list[dict[str, Any]]) -> list[str]:
    frame = spark.createDataFrame(works, schema=WORK)
    return sorted(row["id"] for row in apply_rules(frame, CONFIG).collect())


def test_a_good_work_is_kept(spark: SparkSession) -> None:
    assert kept_ids(spark, [work()]) == ["https://openalex.org/W1"]


def test_a_work_without_an_id_is_dropped(spark: SparkSession) -> None:
    assert kept_ids(spark, [work(id=None)]) == []


def test_the_primary_topic_must_be_in_the_config(spark: SparkSession) -> None:
    other_topic = {"id": "https://openalex.org/T99"}

    assert kept_ids(spark, [work(primary_topic=other_topic)]) == []
    assert kept_ids(spark, [work(primary_topic=None)]) == []


def test_the_start_date_itself_is_kept_and_the_day_before_is_not(spark: SparkSession) -> None:
    on_start = work(id="on", publication_date="2022-01-01")
    day_before = work(id="before", publication_date="2021-12-31")

    assert kept_ids(spark, [on_start, day_before]) == ["on"]


def test_a_work_without_a_date_is_dropped(spark: SparkSession) -> None:
    assert kept_ids(spark, [work(publication_date=None)]) == []


def test_a_work_with_truncated_authors_is_dropped(spark: SparkSession) -> None:
    assert kept_ids(spark, [work(is_authors_truncated=True)]) == []


def test_the_author_cap_itself_is_kept_and_one_more_is_not(spark: SparkSession) -> None:
    at_cap = work(id="at_cap", authorships=[{} for _ in range(100)])
    over_cap = work(id="over_cap", authorships=[{} for _ in range(101)])

    assert kept_ids(spark, [at_cap, over_cap]) == ["at_cap"]


def test_failures_are_counted_per_rule(spark: SparkSession) -> None:
    works = [
        work(id="good"),
        work(id="old", publication_date="2020-01-01"),
        work(id="cut", is_authors_truncated=True),
        work(id="old_and_cut", publication_date="2020-01-01", is_authors_truncated=True),
    ]
    frame = spark.createDataFrame(works, schema=WORK)

    failures = count_failures(frame, CONFIG)

    assert failures["published_since_start_date"] == 2
    assert failures["authors_not_truncated"] == 2  # old_and_cut fails two rules: counted twice
    assert failures["has_id"] == 0


def test_deduplicate_keeps_one_row_per_id(spark: SparkSession) -> None:
    works = [work(id="a"), work(id="a"), work(id="b")]
    frame = spark.createDataFrame(works, schema=WORK)

    ids = sorted(row["id"] for row in deduplicate(frame).collect())

    assert ids == ["a", "b"]


def test_read_pages_gives_one_row_per_work_and_ignores_unknown_keys(
    spark: SparkSession, tmp_path: Path
) -> None:
    page = {
        "meta": {"count": 3, "next_cursor": None},
        "results": [work(id="a", something_new=1), work(id="b"), work(id="c")],
    }
    path = tmp_path / "batch_0" / "page_000000.json.gz"
    path.parent.mkdir()
    path.write_bytes(gzip.compress(json.dumps(page).encode()))

    frame = read_pages(spark, str(tmp_path))

    assert sorted(row["id"] for row in frame.collect()) == ["a", "b", "c"]
    assert "something_new" not in frame.columns
    assert frame.schema == WORK
