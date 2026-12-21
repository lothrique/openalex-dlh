"""
What goes into bronze.works: reading the raw pages, the rules a work must pass, deduplication.
The rules take all their values from extraction_config.yml.
"""

from config import ExtractionConfig
from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F
from works_schema import PAGE


def read_pages(spark: SparkSession, raw_dir: str) -> DataFrame:
    """One row per work from every page file. Keys that are not in the schema are not read."""
    # multiLine: a page file is one JSON document, not one JSON object per line
    pattern = f"{raw_dir}/batch_*/page_*.json.gz"
    pages = spark.read.schema(PAGE).option("multiLine", True).json(pattern)
    return pages.select(F.explode("results").alias("work")).select("work.*")


def rules(config: ExtractionConfig) -> dict[str, Column]:
    """Each rule is True for a work that passes it. A null result counts as not passing."""
    short_topic_id = F.substring_index(F.col("primary_topic.id"), "/", -1)  # URL -> T10025
    return {
        "has_id": F.col("id").isNotNull(),
        "primary_topic_in_config": short_topic_id.isin(list(config.topics)),
        "published_since_start_date": F.col("publication_date") >= config.start_date.isoformat(),
        "authors_not_truncated": ~F.coalesce(F.col("is_authors_truncated"), F.lit(False)),
        "authors_within_cap": F.coalesce(F.size("authorships"), F.lit(0)) <= config.authors_cap,
    }


def apply_rules(works: DataFrame, config: ExtractionConfig) -> DataFrame:
    """Keep the works that pass every rule."""
    for rule in rules(config).values():
        # coalesce: a rule that is null (for example no publication_date) drops the work
        works = works.filter(F.coalesce(rule, F.lit(False)))
    return works


def count_failures(works: DataFrame, config: ExtractionConfig) -> dict[str, int]:
    """How many works fail each rule. A work can fail several, so the numbers can overlap."""
    failures = [
        F.sum(F.when(F.coalesce(rule, F.lit(False)), 0).otherwise(1)).alias(name)
        for name, rule in rules(config).items()
    ]
    row = works.agg(*failures).first()
    return {name: int(row[name] or 0) for name in rules(config)}


def deduplicate(works: DataFrame) -> DataFrame:
    """One row per work id. The copies come from the same API snapshot, so any of them will do."""
    return works.dropDuplicates(["id"])
