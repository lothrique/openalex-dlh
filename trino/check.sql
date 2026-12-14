-- The Trino half of `make check` (see extraction/smoke_check.py).
-- Read the rows Spark wrote and add one computed from them: the next id and the row count.
INSERT INTO iceberg.smoke.check_table
SELECT
    max(id) + 1,
    'trino read ' || CAST(count(*) AS varchar)
FROM iceberg.smoke.check_table;
