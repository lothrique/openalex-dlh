"""A small OpenAlex API client. It never prints a URL: the api_key is part of every request."""

import httpx
import os
from config import ExtractionConfig
from typing import Any

BASE_URL = "https://api.openalex.org"
COST_PER_LIST_REQUEST = 0.0001  # dollars; singleton lookups are free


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
    def __init__(self, config: ExtractionConfig) -> None:
        self.config = config
        self.requests = 0
        self._key = os.environ.get("OPENALEX_API_KEY", "")
        if not self._key:
            raise APIError("OPENALEX_API_KEY is empty: set it in .env")
        self._http = httpx.Client(base_url=BASE_URL, timeout=60)

    @property
    def cost(self) -> float:
        return self.requests * COST_PER_LIST_REQUEST

    def get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        """GET a list or group_by request. Always sends corpus, so every result says which one."""
        request_params = {**params, "corpus": self.config.corpus, "api_key": self._key}
        self.requests += 1
        try:
            response = self._http.get(path, params=request_params)
        except httpx.HTTPError as error:
            # `from None`: the original error text contains the URL, and with it the key
            raise APIError(f"request failed: {type(error).__name__}") from None
        if response.status_code != 200:
            raise APIError(f"HTTP {response.status_code}: {response.text[:300]}")
        return response.json()
