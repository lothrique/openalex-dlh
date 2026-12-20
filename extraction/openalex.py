"""A small OpenAlex API client. It never prints a URL: the api_key is part of every request."""

import httpx
import os
import time
from config import ExtractionConfig
from typing import Any

BASE_URL = "https://api.openalex.org"
COST_PER_LIST_REQUEST = 0.0001  # dollars; singleton lookups are free
MAX_ATTEMPTS = 5
MAX_WAIT_SECONDS = 60


class APIError(Exception):
    """A failed request. The message never contains the URL, so it is safe to print."""


def works_filter(
    config: ExtractionConfig, topics: tuple[str, ...], since_start: bool = True
) -> str:
    """The works filter for some topics: primary topic, author cap and, optionally, start date."""
    parts = [f"primary_topic.id:{'|'.join(topics)}", config.authors_count_filter]
    if since_start:
        parts.append(f"from_publication_date:{config.start_date.isoformat()}")
    return ",".join(parts)


class OpenAlexClient:
    def __init__(
        self, config: ExtractionConfig, transport: httpx.BaseTransport | None = None
    ) -> None:
        """`transport` is for tests: they pass a fake one so no real request is made."""
        self.config = config
        self.requests = 0
        self.sleep = time.sleep  # tests replace it so retries do not wait
        self._key = os.environ.get("OPENALEX_API_KEY", "")
        if not self._key:
            raise APIError("OPENALEX_API_KEY is empty: set it in .env")
        self._http = httpx.Client(base_url=BASE_URL, timeout=60, transport=transport)

    @property
    def cost(self) -> float:
        return self.requests * COST_PER_LIST_REQUEST

    def get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        """
        GET a list or group_by request. Always sends corpus, so every result says which one.
        Retries 429, 5xx and network errors up to MAX_ATTEMPTS times; each attempt is a request.
        """
        request_params = {**params, "corpus": self.config.corpus, "api_key": self._key}
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self.requests += 1
            wait = min(2**attempt, MAX_WAIT_SECONDS)
            try:
                response = self._http.get(path, params=request_params)
            except httpx.HTTPError as error:
                # Only the class name: the error text contains the URL, and with it the key
                reason = f"request failed: {type(error).__name__}"
            else:
                if response.status_code == 200:
                    return response.json()
                reason = f"HTTP {response.status_code}: {response.text[:300]}"
                if response.status_code != 429 and response.status_code < 500:
                    raise APIError(reason)  # a 4xx like 400 or 403 will not fix itself
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    wait = min(int(retry_after), MAX_WAIT_SECONDS)
            if attempt < MAX_ATTEMPTS:
                self.sleep(wait)
        raise APIError(f"gave up after {MAX_ATTEMPTS} attempts: {reason}")  # type: ignore
