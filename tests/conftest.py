"""CI has no PySpark: the tests in tests/spark only run in the spark container (make test-spark)."""

from importlib.util import find_spec

collect_ignore_glob = [] if find_spec("pyspark") else ["spark"]
