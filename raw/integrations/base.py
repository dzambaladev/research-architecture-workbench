"""Provider contracts and small standard-library HTTP client."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

@dataclass
class PublicationRecord:
    title: str | None = None
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    doi: str | None = None
    url: str | None = None
    publisher: str | None = None
    publication_type: str | None = None
    abstract: str | None = None
    import_method: str | None = None
    raw_metadata: dict = field(default_factory=dict)

class ProviderError(RuntimeError):
    def __init__(self, provider: str, message: str, status_code: int | None = None):
        super().__init__(f"{provider}: {message}")
        self.provider, self.status_code = provider, status_code

class ProviderNotFound(ProviderError):
    pass

def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()

def request_json(url: str, provider: str, timeout: float = 12.0) -> dict:
    request = Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "RAW-Workbench/0.1 (local research tool)",
    })
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            raise ProviderNotFound(provider, "record not found", exc.code) from exc
        raise ProviderError(provider, f"HTTP {exc.code}", exc.code) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise ProviderError(provider, f"transport failure: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderError(provider, f"invalid JSON response: {exc}") from exc
    if not isinstance(payload, dict):
        raise ProviderError(provider, "unexpected response shape")
    return payload

class ProviderAdapter:
    name = "provider"
    def lookup_doi(self, doi: str) -> PublicationRecord:
        raise NotImplementedError
    def search(self, query: str, limit: int = 10) -> list[PublicationRecord]:
        raise NotImplementedError
