"""
Load the OpenAlex reference tables from the public snapshot into iceberg.bronze.
Run inside the spark container: spark-submit extraction/load_reference.py
Safe to re-run: each table is replaced by the full current snapshot.
"""

import tempfile
from pyspark.sql import SparkSession
from snapshot import ENTITIES, check_row_count, download, read_manifest

SCHEMA = "bronze"


def expire_old_snapshots(spark: SparkSession, table: str) -> None:
    """Keep only the current snapshot, so the replaced files are deleted from the bucket."""
    spark.sql(f"""
        CALL iceberg.system.expire_snapshots(
            table => 'iceberg.{SCHEMA}.{table}',
            older_than => current_timestamp(),
            retain_last => 1
        )
    """)


def load(spark: SparkSession, entity: str, folder: str) -> int:
    """Replace iceberg.bronze.<entity> with the current snapshot and return its row count."""
    manifest = read_manifest(entity)
    # mergeSchema: the files were written on different days and may not have the same columns
    data = spark.read.option("mergeSchema", "true").parquet(*download(manifest, folder))

    rows = data.count()
    check_row_count(entity, rows, manifest)

    # The files in folder are read again here, so they must still exist
    # fmt: off
    data.writeTo(f"iceberg.{SCHEMA}.{entity}") \
        .tableProperty("format-version", "2") \
        .createOrReplace()
    # fmt: on
    expire_old_snapshots(spark, entity)
    return rows


if __name__ == "__main__":
    session = SparkSession.builder.appName("load-reference").getOrCreate()
    session.sparkContext.setLogLevel("WARN")
    session.sql(f"CREATE NAMESPACE IF NOT EXISTS iceberg.{SCHEMA}")
    for name in ENTITIES:
        with tempfile.TemporaryDirectory() as temp_folder:
            row_count = load(session, name, temp_folder)
        print(f"loaded {SCHEMA}.{name}: {row_count} rows")
    session.stop()
