"""
Load the raw works pages in data/raw/works into iceberg.bronze.works.
Run inside the spark container: make load-works
Safe to re-run: MERGE INTO updates a work that is already there and inserts the new ones.
Every row a load writes is stamped with loaded_at, so dbt can pick up only those rows.
"""

import gzip
import json
from config import load_config
from iceberg_utils import expire_old_snapshots
from pathlib import Path
from pull_works import RAW_DIR
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from works_rules import apply_rules, count_failures, deduplicate, read_pages
from works_schema import WORK, unknown_fields

TABLE = "bronze.works"
TARGET = f"iceberg.{TABLE}"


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


def create_table(spark: SparkSession, table: str) -> None:
    """
    Create the table with the columns of the schema if it does not exist yet, then add loaded_at
    if it is missing. Rows loaded before the column existed keep a NULL there.
    """
    if not spark.catalog.tableExists(table):
        # fmt: off
        spark.createDataFrame([], WORK).writeTo(table) \
            .tableProperty("format-version", "2") \
            .create()
        # fmt: on
    if "loaded_at" not in spark.table(table).columns:
        spark.sql(f"ALTER TABLE {table} ADD COLUMN loaded_at timestamp")


def merge_works(spark: SparkSession, works: DataFrame, table: str) -> None:
    """Update the works already in the table and insert the others. `works` has unique ids."""
    # current_timestamp() is fixed once per query: all rows of one load get the same value
    works.withColumn("loaded_at", F.current_timestamp()).createOrReplaceTempView("incoming")
    spark.sql(f"""
        MERGE INTO {table} AS target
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

    create_table(spark, TARGET)
    before = spark.table(TARGET).count()
    merge_works(spark, unique, TARGET)
    after = spark.table(TARGET).count()
    print(f"{TABLE}: {before} -> {after} rows ({after - before} inserted)")

    expire_old_snapshots(spark, TABLE)
    spark.stop()


if __name__ == "__main__":
    main()
