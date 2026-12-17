"""
The Spark half of `make check`: Spark writes, Trino adds a row, Spark verifies.
Run inside the spark container: spark-submit extraction/smoke_check.py write|verify
The Trino half is trino/check.sql.
"""

import sys
from pyspark.sql import SparkSession

SCHEMA = "iceberg.smoke"
TABLE = f"{SCHEMA}.check_table"

# Ids 1-3 come from Spark (2 and 3 through MERGE), id 4 from Trino.
# The text of row 4 is the number of rows Trino saw when it read the table.
EXPECTED_ROWS = [(1, "inserted"), (2, "merged"), (3, "merged"), (4, "trino read 3")]


def write(spark: SparkSession) -> None:
    """Create a format-version 2 table, insert two rows, then MERGE into it."""
    # A failed run leaves the table behind for inspection, so remove it first
    spark.sql(f"DROP TABLE IF EXISTS {TABLE}")
    spark.sql(f"CREATE NAMESPACE IF NOT EXISTS {SCHEMA}")
    spark.sql(
        f"CREATE TABLE {TABLE} (id INT, note STRING) USING iceberg "
        "TBLPROPERTIES ('format-version' = '2')"
    )
    spark.sql(f"INSERT INTO {TABLE} VALUES (1, 'inserted'), (2, 'inserted')")
    spark.sql(f"""
        MERGE INTO {TABLE} AS target
        USING (SELECT * FROM VALUES (2, 'merged'), (3, 'merged') AS v (id, note)) AS source
        ON target.id = source.id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)


def verify(spark: SparkSession) -> None:
    """Check the format version and the rows, show the data files, then clean up."""
    properties = spark.sql(f"SHOW TBLPROPERTIES {TABLE}").collect()
    format_version = dict(properties).get("format-version")
    if format_version != "2":
        raise SystemExit(f"FAILED: format-version is {format_version}, expected 2")

    rows = [tuple(row) for row in spark.sql(f"SELECT id, note FROM {TABLE} ORDER BY id").collect()]
    if rows != EXPECTED_ROWS:
        raise SystemExit(f"FAILED: rows are {rows}, expected {EXPECTED_ROWS}")

    print("Data files in the bucket:")
    for data_file in spark.sql(f"SELECT file_path FROM {TABLE}.files").collect():
        print(f"  {data_file.file_path}")

    # No PURGE: Lakekeeper deletes the files itself a moment later, and Spark's own purge races it
    spark.sql(f"DROP TABLE {TABLE}")
    spark.sql(f"DROP NAMESPACE {SCHEMA}")
    print("OK: Spark and Trino read and wrote the same Iceberg table")


if __name__ == "__main__":
    steps = {"write": write, "verify": verify}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        raise SystemExit("usage: smoke_check.py write|verify")

    session = SparkSession.builder.appName("smoke-check").getOrCreate()
    session.sparkContext.setLogLevel("WARN")
    steps[sys.argv[1]](session)
    session.stop()
