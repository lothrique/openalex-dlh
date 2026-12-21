"""
The explicit Spark schema of a work, as pulled with SELECT in pull_works.py.
Written from 200 real works and from the `work`, `authorship` and `award` schemas in
https://help.openalex.org/openapi.json. Fields the sample cannot prove (empty arrays, nulls) follow
that spec. Every field is nullable: the API may leave any of them out.

A schema lists the fields to keep: Spark drops a key it does not know without any warning, so
unknown_fields() below finds keys that appear in the data but not here.
"""

from pyspark.sql.types import (
    ArrayType,
    BooleanType,
    DataType,
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
)
from typing import Any


def struct(**fields: DataType) -> StructType:
    return StructType([StructField(name, data_type, True) for name, data_type in fields.items()])


STRING = StringType()
STRINGS = ArrayType(STRING)
# Id and name of a topic level (subfield, field, domain), a contributor role, ...
ID_AND_NAME = struct(id=STRING, display_name=STRING)

INSTITUTION = struct(
    id=STRING,
    display_name=STRING,
    ror=STRING,
    country_code=STRING,
    type=STRING,
    lineage=STRINGS,
)

AUTHORSHIP = struct(
    author_position=STRING,
    author=struct(
        id=STRING,
        display_name=STRING,
        orcid=STRING,
        type=STRING,
        observed_orcids=STRINGS,
    ),
    institutions=ArrayType(INSTITUTION),
    countries=STRINGS,
    is_corresponding=BooleanType(),
    contributor_roles=ArrayType(ID_AND_NAME),
    acted_on_behalf_of=ArrayType(ID_AND_NAME),  # the API says it is empty today
    raw_author_name=STRING,
    raw_affiliation_strings=STRINGS,
    affiliations=ArrayType(struct(raw_affiliation_string=STRING, institution_ids=STRINGS)),
    raw_orcid=STRING,
)

PRIMARY_TOPIC = struct(
    id=STRING,
    display_name=STRING,
    score=DoubleType(),
    subfield=ID_AND_NAME,
    field=ID_AND_NAME,
    domain=ID_AND_NAME,
)

AWARD = struct(
    id=STRING,
    display_name=STRING,
    funder_award_id=STRING,
    funder_id=STRING,
    funder_display_name=STRING,
    doi=STRING,
)

FUNDER = struct(id=STRING, display_name=STRING, ror=STRING)

WORK = struct(
    id=STRING,
    doi=STRING,
    display_name=STRING,
    publication_year=IntegerType(),
    publication_date=STRING,  # as delivered (YYYY-MM-DD); silver turns it into a date
    cited_by_count=LongType(),
    primary_topic=PRIMARY_TOPIC,
    authorships=ArrayType(AUTHORSHIP),
    awards=ArrayType(AWARD),
    is_authors_truncated=BooleanType(),
    funders=ArrayType(FUNDER),
    referenced_works=STRINGS,
)

# A page file is {"meta": {...}, "results": [work, ...]}; only the results are read
PAGE = struct(results=ArrayType(WORK))


def unknown_fields(value: Any, data_type: DataType, path: str = "work") -> set[str]:
    """Paths of keys in `value` (parsed JSON) that `data_type` does not have."""
    found: set[str] = set()
    if isinstance(data_type, StructType) and isinstance(value, dict):
        known = {field.name: field.dataType for field in data_type.fields}
        for key, child in value.items():
            if key in known:
                found |= unknown_fields(child, known[key], f"{path}.{key}")
            else:
                found.add(f"{path}.{key}")
    elif isinstance(data_type, ArrayType) and isinstance(value, list):
        for child in value:
            found |= unknown_fields(child, data_type.elementType, f"{path}[]")
    return found
