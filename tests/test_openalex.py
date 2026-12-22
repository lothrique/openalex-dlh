"""The works filter is built from the config and the client refuses to run without a key."""

import pytest
from config import ExtractionConfig, load_config
from openalex import APIError, OpenAlexClient, works_filter


def config() -> ExtractionConfig:
    return load_config()


def test_filter_has_primary_topics_author_cap_and_start_date() -> None:
    result = works_filter(config(), ("T10025", "T10048"))

    start = config().start_date.isoformat()  # the date itself lives only in the config file
    assert result == (
        f"primary_topic.id:T10025|T10048,authors_count:<101,from_publication_date:{start}"
    )


def test_filter_can_leave_out_the_start_date_for_counting_all_years() -> None:
    result = works_filter(config(), ("T10025",), since_start=False)

    assert result == "primary_topic.id:T10025,authors_count:<101"


def test_client_needs_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENALEX_API_KEY", "")

    with pytest.raises(APIError, match="OPENALEX_API_KEY is empty"):
        OpenAlexClient(config())


def test_cost_is_one_ten_thousandth_of_a_dollar_per_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENALEX_API_KEY", "not-a-real-key")
    client = OpenAlexClient(config())
    client.requests = 5000

    assert client.cost == pytest.approx(0.5)
