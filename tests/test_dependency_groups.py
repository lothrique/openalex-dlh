"""PySpark is large: it has its own dependency group, which CI does not install."""

import tomllib
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_pyspark_is_only_in_the_spark_group() -> None:
    config = tomllib.loads(PYPROJECT.read_text())
    groups = config["dependency-groups"]
    # Without a setting, uv installs only the "dev" group by default
    default_groups = config.get("tool", {}).get("uv", {}).get("default-groups", ["dev"])

    assert any(dependency.startswith("pyspark==") for dependency in groups["spark"])
    assert not any("pyspark" in dependency for dependency in groups["dev"])
    assert not any("pyspark" in dependency for dependency in config["project"]["dependencies"])
    assert "spark" not in default_groups
