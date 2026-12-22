"""extraction_config.yml is read and checked before any API call is made."""

import pytest
from config import CONFIG_PATH, load_config, parse_config
from datetime import date
from typing import Any


def valid_raw() -> dict[str, Any]:
    return {
        "topics": [f"T{number}" for number in range(10001, 10025)],
        "start_date": "2022-01-01",
        "corpus": "core",
        "authors_cap": 100,
        "max_works": 1000,
        "batch_size": 10,
    }


def test_the_real_config_file_is_valid() -> None:
    config = load_config(CONFIG_PATH)

    assert len(config.topics) == 24
    assert config.corpus == "core"
    assert config.start_date < date.today()  # the value itself lives only in the config file


def test_topics_are_split_into_batches_of_at_most_batch_size() -> None:
    batches = parse_config(valid_raw()).topic_batches()

    assert [len(batch) for batch in batches] == [10, 10, 4]
    assert batches[0][0] == "T10001"
    assert batches[2][-1] == "T10024"


def test_author_cap_becomes_a_less_than_filter() -> None:
    raw = valid_raw() | {"authors_cap": 50}

    assert parse_config(raw).authors_count_filter == "authors_count:<51"


def test_yaml_dates_and_strings_are_both_accepted() -> None:
    from_yaml_date = parse_config(valid_raw() | {"start_date": date(2020, 5, 1)})
    from_string = parse_config(valid_raw() | {"start_date": "2020-05-01"})

    assert from_yaml_date.start_date == from_string.start_date == date(2020, 5, 1)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"corpus": "everything"}, "corpus must be one of"),
        ({"authors_cap": 101}, "authors_cap must be 1 to 100"),
        ({"authors_cap": 0}, "authors_cap must be 1 to 100"),
        ({"batch_size": 11}, "batch_size must be 1 to 10"),
        ({"max_works": 0}, "max_works must be positive"),
        ({"topics": ["T1", "topic-2"]}, "topics must be ids like T10025"),
        ({"topics": []}, "topics must be ids like T10025"),
        ({"topics": ["T1", "T1"]}, "the same id twice"),
        ({"start_date": "01/01/2022"}, "Invalid isoformat string"),
    ],
)
def test_bad_values_are_rejected(change: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_config(valid_raw() | change)


def test_a_missing_key_is_named() -> None:
    raw = valid_raw()
    del raw["corpus"]

    with pytest.raises(ValueError, match="missing: \\['corpus'\\]"):
        parse_config(raw)
