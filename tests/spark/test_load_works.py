"""The schema guard refuses unknown keys, and a load stamps the rows it writes with loaded_at."""

import gzip
import json
import pytest
from load_works import check_schema_covers_pages, create_table, merge_works
from pathlib import Path
from pyspark.sql import SparkSession
from typing import Any
from works_schema import WORK


@pytest.fixture(scope="module")
def catalog(spark: SparkSession, tmp_path_factory: pytest.TempPathFactory) -> str:
    """A throwaway Iceberg catalog on the local disk, so no test touches the lakehouse."""
    spark.conf.set("spark.sql.catalog.scratch", "org.apache.iceberg.spark.SparkCatalog")
    spark.conf.set("spark.sql.catalog.scratch.type", "hadoop")
    spark.conf.set("spark.sql.catalog.scratch.warehouse", str(tmp_path_factory.mktemp("warehouse")))
    return "scratch"


def test_a_new_table_is_created_with_loaded_at(spark: SparkSession, catalog: str) -> None:
    table = f"{catalog}.bronze.new_works"

    create_table(spark, table)

    assert spark.table(table).columns == [*WORK.fieldNames(), "loaded_at"]


def test_an_old_table_gets_loaded_at_and_only_merged_rows_are_stamped(
    spark: SparkSession, catalog: str
) -> None:
    table = f"{catalog}.bronze.old_works"
    spark.createDataFrame([{"id": "W1"}, {"id": "W2"}], schema=WORK).writeTo(table).create()

    create_table(spark, table)
    create_table(spark, table)  # a second load finds the column and adds nothing
    incoming = spark.createDataFrame([{"id": "W2"}, {"id": "W3"}], schema=WORK)
    merge_works(spark, incoming, table)

    stamps = {row["id"]: row["loaded_at"] for row in spark.table(table).collect()}
    assert stamps["W1"] is None
    assert stamps["W2"] is not None
    assert stamps["W3"] == stamps["W2"]


def write_page(path: Path, works: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps({"meta": {}, "results": works}).encode()))


def test_pages_that_match_the_schema_pass(tmp_path: Path) -> None:
    write_page(tmp_path / "batch_0" / "page_000000.json.gz", [{"id": "W1", "doi": None}])

    check_schema_covers_pages(tmp_path)


def test_a_new_key_in_a_page_is_refused_and_named(tmp_path: Path) -> None:
    works = [{"id": "W1", "authorships": [{"author": {"id": "A1", "pronouns": "x"}}]}]
    write_page(tmp_path / "batch_0" / "page_000000.json.gz", works)

    with pytest.raises(ValueError, match=r"work.authorships\[\].author.pronouns"):
        check_schema_covers_pages(tmp_path)


def test_the_last_page_of_a_batch_is_checked_too(tmp_path: Path) -> None:
    write_page(tmp_path / "batch_0" / "page_000000.json.gz", [{"id": "W1"}])
    write_page(tmp_path / "batch_0" / "page_000001.json.gz", [{"id": "W2"}])
    write_page(tmp_path / "batch_0" / "page_000002.json.gz", [{"id": "W3", "surprise": 1}])

    with pytest.raises(ValueError, match="work.surprise"):
        check_schema_covers_pages(tmp_path)
