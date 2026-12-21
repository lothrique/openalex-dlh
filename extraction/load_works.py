"""
Load the raw works pages in data/raw/works into iceberg.bronze.works.
Run inside the spark container: make load-works
Safe to re-run: MERGE INTO updates a work that is already there and inserts the new ones.
"""

import gzip
import json
from config import load_config
from iceberg_utils import expire_old_snapshots
from pathlib import Path
from pull_works import RAW_DIR
from pyspark.sql import DataFrame, SparkSession
from works_rules import apply_rules, count_failures, deduplicate, read_pages
from works_schema import WORK, unknown_fields

TABLE = "bronze.works"


def check_schema_covers_pages(raw_dir: Path = RAW_DIR) -> None:
    """
    Fail if a page has a key that works_schema.py does not list: Spark would drop it silently.
    Reads the first and last page of every batch, not all of them: Spark exists to avoid that.
    """
    unknown: set[str] = set()
    for batch_dir in sorted(raw_dir.glob("batch_*")):
        pages = sorted(batch_dir.glob("page_*.json.gz"))
        for page_path in {pages[0], pages[-1]}:
            with gzip.open(page_path) as page_file:
                for work in json.load(page_file)["results"]:
                    unknown |= unknown_fields(work, WORK)
    if unknown:
        raise ValueError(f"keys missing from works_schema.py: {sorted(unknown)}")


def create_table(spark: SparkSession) -> None:
    """Create bronze.works, with the columns of the schema, if it does not exist yet."""
    if spark.catalog.tableExists(f"iceberg.{TABLE}"):
        return
    # fmt: off
    spark.createDataFrame([], WORK).writeTo(f"iceberg.{TABLE}") \
        .tableProperty("format-version", "2") \
        .create()
    # fmt: on


def merge_works(spark: SparkSession, works: DataFrame) -> None:
    """Update the works already in bronze.works and insert the others. `works` has unique ids."""
    works.createOrReplaceTempView("incoming")
    spark.sql(f"""
        MERGE INTO iceberg.{TABLE} AS target
        USING incoming AS source
        ON target.id = source.id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)


def main() -> None:
    config = load_config()
    check_schema_covers_pages()

    spark = SparkSession.builder.appName("load-works").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    spark.sql("CREATE NAMESPACE IF NOT EXISTS iceberg.bronze")

    # cache: the pages are parsed once, not again for every number printed below
    works = read_pages(spark, str(RAW_DIR)).cache()
    print(f"works read from the pages: {works.count()}")
    for rule, failed in count_failures(works, config).items():
        print(f"  fail {rule}: {failed}")

    unique = deduplicate(apply_rules(works, config))
    print(f"works to load (rules passed, one row per id): {unique.count()}")

    create_table(spark)
    before = spark.table(f"iceberg.{TABLE}").count()
    merge_works(spark, unique)
    after = spark.table(f"iceberg.{TABLE}").count()
    print(f"{TABLE}: {before} -> {after} rows ({after - before} inserted)")

    expire_old_snapshots(spark, TABLE)
    spark.stop()


if __name__ == "__main__":
    main()
