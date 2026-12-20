"""Small Iceberg helpers shared by the loading jobs."""

from pyspark.sql import SparkSession


def expire_old_snapshots(spark: SparkSession, table: str) -> None:
    """
    Keep only the current snapshot, so replaced and rewritten files are deleted from the bucket.
    `table` is the full name, for example bronze.works.
    """
    spark.sql(f"""
        CALL iceberg.system.expire_snapshots(
            table => 'iceberg.{table}',
            older_than => current_timestamp(),
            retain_last => 1
        )
    """)
