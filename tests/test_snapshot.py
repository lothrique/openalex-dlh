"""The snapshot helpers that do not need the network or Spark."""

import pytest
from snapshot import check_row_count, https_url


def test_https_url_points_to_the_public_bucket() -> None:
    s3_url = "s3://openalex/data/parquet/topics/updated_date=2026-10-05/part_0000.parquet"

    assert https_url(s3_url) == (
        "https://openalex.s3.amazonaws.com/data/parquet/topics/updated_date=2026-10-05/part_0000.parquet"
    )


def test_check_row_count_accepts_the_manifest_count() -> None:
    check_row_count("topics", 4516, {"record_count": 4516})


def test_check_row_count_rejects_a_different_count() -> None:
    with pytest.raises(ValueError, match="read 4515 rows, the manifest lists 4516"):
        check_row_count("topics", 4515, {"record_count": 4516})
