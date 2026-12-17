"""
Print the Parquet types and sample rows of the OpenAlex reference tables.
Run inside the spark container: spark-submit extraction/inspect_snapshot.py
Nothing is written to the lakehouse; the downloads are deleted at the end.
"""

import tempfile
from pyspark.sql import SparkSession
from snapshot import ENTITIES, download, read_manifest


def inspect(spark: SparkSession, entity: str, folder: str) -> None:
    manifest = read_manifest(entity)
    # mergeSchema: the files were written on different days and may not have the same columns
    table = spark.read.option("mergeSchema", "true").parquet(*download(manifest, folder))

    print(f"\n===== {entity}: snapshot of {manifest['date']}")
    print(f"files: {len(manifest['files'])}, bytes: {manifest['content_length']}")
    rows = table.count()
    print(f"rows: {rows} (manifest: {manifest['record_count']})")
    print(f"distinct ids: {table.select('id').distinct().count()}")
    table.printSchema()
    table.show(2, truncate=80, vertical=True)


if __name__ == "__main__":
    session = SparkSession.builder.appName("inspect-snapshot").getOrCreate()
    session.sparkContext.setLogLevel("WARN")
    for name in ENTITIES:
        with tempfile.TemporaryDirectory() as temp_folder:
            inspect(session, name, temp_folder)
    session.stop()
