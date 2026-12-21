"""unknown_fields finds keys that the schema would silently drop."""

from works_schema import AUTHORSHIP, WORK, unknown_fields


def test_a_work_that_matches_the_schema_has_no_unknown_fields() -> None:
    work = {
        "id": "W1",
        "primary_topic": {"id": "T1", "domain": {"id": "D1"}},
        "authorships": [{"author": {"id": "A1"}, "institutions": [{"id": "I1"}]}],
    }

    assert unknown_fields(work, WORK) == set()


def test_a_new_key_is_reported_with_its_path() -> None:
    work = {
        "id": "W1",
        "new_top_level_field": 1,
        "primary_topic": {"id": "T1", "domain": {"id": "D1", "colour": "red"}},
        "authorships": [{"author": {"id": "A1", "pronouns": "x"}}],
    }

    assert unknown_fields(work, WORK) == {
        "work.new_top_level_field",
        "work.primary_topic.domain.colour",
        "work.authorships[].author.pronouns",
    }


def test_the_path_starts_from_the_name_it_is_given() -> None:
    assert unknown_fields({"surprise": 1}, AUTHORSHIP, "authorship") == {"authorship.surprise"}
