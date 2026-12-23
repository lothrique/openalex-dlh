"""
Download one small reference table from the public OpenAlex snapshot.
Only for the small entities: never call this for works, authors or awards.
"""

import json
import urllib.request
from pathlib import Path
from typing import Any

ENTITIES = ("topics", "subfields", "fields", "countries", "institutions", "funders")

S3_PREFIX = "s3://openalex/"
HTTPS_PREFIX = "https://openalex.s3.amazonaws.com/"


def read_manifest(entity: str) -> dict[str, Any]:
    """Return the manifest: record count, total size and the list of Parquet files."""
    url = f"{HTTPS_PREFIX}data/parquet/{entity}/manifest.json"
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def https_url(s3_url: str) -> str:
    """Turn an s3://openalex/... url from a manifest into a public https url."""
    return s3_url.replace(S3_PREFIX, HTTPS_PREFIX, 1)


def check_row_count(entity: str, rows: int, manifest: dict[str, Any]) -> None:
    """Fail if the rows we read are not the rows the manifest promised."""
    expected = manifest["record_count"]
    if rows != expected:
        raise ValueError(f"{entity}: read {rows} rows, the manifest lists {expected}")


def download(manifest: dict[str, Any], folder: str) -> list[str]:
    """Download every file the manifest lists into folder and return the local paths."""
    paths = []
    for number, item in enumerate(manifest["files"]):
        url = https_url(item["url"])
        # Every partition has a part_0000.parquet, so number the local files
        path = Path(folder) / f"{number:04d}.parquet"
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
        paths.append(str(path))
    return paths
