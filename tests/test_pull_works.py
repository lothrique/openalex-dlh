"""The pull pages through the API, resumes from its state file and never leaks the key."""

import gzip
import httpx
import json
import pytest
from config import ExtractionConfig, load_config
from dataclasses import replace
from openalex import MAX_ATTEMPTS, APIError, OpenAlexClient
from pathlib import Path
from pull_works import APPROVAL_LIMIT, PAGE_SIZE, SELECT, load_state, pull, total_works

KEY = "not-a-real-key"


def one_batch_config() -> ExtractionConfig:
    """The real config cut to 3 topics, so there is a single topic batch."""
    config = load_config()
    return replace(config, topics=config.topics[:3])


def fake_api(available: int) -> httpx.MockTransport:
    """An API with `available` works. The cursor is the offset of the next page."""

    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        start = 0 if params["cursor"] == "*" else int(params["cursor"])
        stop = min(start + int(params["per_page"]), available)
        works = [
            {"id": f"https://openalex.org/W{n}", "authorships": [{"n": n}]}
            for n in range(start, stop)
        ]
        next_cursor = str(stop) if stop < available else None
        return httpx.Response(200, json={"meta": {"next_cursor": next_cursor}, "results": works})

    return httpx.MockTransport(handler)


def make_client(monkeypatch: pytest.MonkeyPatch, transport: httpx.MockTransport) -> OpenAlexClient:
    monkeypatch.setenv("OPENALEX_API_KEY", KEY)
    client = OpenAlexClient(one_batch_config(), transport=transport)
    client.sleep = lambda seconds: None
    return client


def read_page(path: Path) -> dict:
    return json.loads(gzip.decompress(path.read_bytes()))


def test_pull_stops_at_the_limit_after_whole_pages(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    client = make_client(monkeypatch, fake_api(available=250))

    state = pull(client, limit=200, raw_dir=tmp_path)

    assert total_works(state) == 200
    assert client.requests == 2
    assert sorted(path.name for path in (tmp_path / "batch_0").iterdir()) == [
        "page_000000.json.gz",
        "page_000001.json.gz",
    ]


def test_pull_marks_the_batch_done_when_the_api_runs_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    client = make_client(monkeypatch, fake_api(available=150))

    state = pull(client, limit=1000, raw_dir=tmp_path)

    assert total_works(state) == 150
    assert state["batches"][0]["done"] is True


def test_a_second_run_resumes_from_the_cursor_without_duplicates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pull(make_client(monkeypatch, fake_api(250)), limit=100, raw_dir=tmp_path)
    second = make_client(monkeypatch, fake_api(250))

    state = pull(second, limit=300, raw_dir=tmp_path)

    ids = [
        work["id"]
        for path in sorted((tmp_path / "batch_0").iterdir())
        for work in read_page(path)["results"]
    ]
    assert second.requests == 2  # pages 2 and 3 only
    assert total_works(state) == 250
    assert len(ids) == len(set(ids)) == 250


def test_running_again_with_the_same_limit_makes_no_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pull(make_client(monkeypatch, fake_api(250)), limit=200, raw_dir=tmp_path)
    again = make_client(monkeypatch, fake_api(250))

    pull(again, limit=200, raw_dir=tmp_path)

    assert again.requests == 0


def test_pages_keep_the_nested_works_whole(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pull(make_client(monkeypatch, fake_api(10)), limit=10, raw_dir=tmp_path)

    page = read_page(tmp_path / "batch_0" / "page_000000.json.gz")

    assert page["results"][3] == {"id": "https://openalex.org/W3", "authorships": [{"n": 3}]}
    assert not list(tmp_path.rglob("*.tmp"))


def test_a_changed_config_is_refused_instead_of_mixing_filters(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pull(make_client(monkeypatch, fake_api(10)), limit=10, raw_dir=tmp_path)
    other = replace(one_batch_config(), start_date=one_batch_config().start_date.replace(year=2023))

    with pytest.raises(APIError, match="extraction_config.yml changed"):
        load_state(other, tmp_path)


def test_the_request_selects_the_chosen_fields_and_never_the_abstract() -> None:
    fields = SELECT.split(",")

    assert len(fields) == 12
    assert {"id", "primary_topic", "authorships", "awards", "is_authors_truncated"} <= set(fields)
    assert "abstract_inverted_index" not in fields
    assert PAGE_SIZE == 100
    assert APPROVAL_LIMIT == 10_000


def test_a_server_error_is_retried_and_retry_after_is_honoured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers = [
        httpx.Response(503),
        httpx.Response(429, headers={"Retry-After": "7"}),
        httpx.Response(200, json={"meta": {}, "results": []}),
    ]
    transport = httpx.MockTransport(lambda request: answers.pop(0))
    client = make_client(monkeypatch, transport)
    waits: list[float] = []
    client.sleep = waits.append

    client.get("/works", {})

    assert client.requests == 3
    assert waits == [2, 7]  # 2 ** attempt for the first retry, then the server's Retry-After


def test_the_client_gives_up_after_the_maximum_number_of_attempts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(500)))

    with pytest.raises(APIError, match="gave up"):
        client.get("/works", {})

    assert client.requests == MAX_ATTEMPTS


def test_a_client_error_is_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(403)))

    with pytest.raises(APIError, match="HTTP 403"):
        client.get("/works", {})

    assert client.requests == 1


def test_a_network_error_does_not_leak_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot connect to {request.url}")

    client = make_client(monkeypatch, httpx.MockTransport(broken))

    with pytest.raises(APIError) as error:
        client.get("/works", {})

    assert KEY not in str(error.value)
    assert "ConnectError" in str(error.value)
