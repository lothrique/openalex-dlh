"""The schema guard refuses pages that have keys the schema would silently drop."""

import gzip
import json
import pytest
from load_works import check_schema_covers_pages
from pathlib import Path
from typing import Any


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
