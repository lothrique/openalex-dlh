"""Secrets must never be committed: check that git ignores them."""

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def is_ignored(path: str) -> bool:
    """True if git would ignore `path` (it does not need to exist)."""
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", "--no-index", path],
        cwd=REPO_ROOT,
        check=False,
    )
    return result.returncode == 0


@pytest.mark.parametrize("path", [".env"])
def test_path_is_ignored(path: str) -> None:
    assert is_ignored(path)


@pytest.mark.parametrize("path", [".env.example", "pyproject.toml"])
def test_path_is_tracked(path: str) -> None:
    assert not is_ignored(path)
