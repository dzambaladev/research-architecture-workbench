"""DOI normalization and provider resolution."""
from __future__ import annotations
import re
from urllib.parse import unquote, urlsplit
from raw.integrations.base import ProviderError, ProviderNotFound, utc_timestamp

_DOI = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)

def normalize_doi(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("DOI must be a non-empty string")
    raw = value.strip()
    if raw.lower().startswith("doi:"):
        raw = raw[4:].strip()
    if raw.lower().startswith(("http://", "https://")):
        parts = urlsplit(raw)
        if parts.netloc.lower() not in {"doi.org", "www.doi.org", "dx.doi.org"}:
            raise ValueError("URL is not a DOI resolver URL")
        raw = parts.path.lstrip("/")
    raw = unquote(raw).strip().rstrip(".,;")
    if not _DOI.fullmatch(raw):
        raise ValueError(f"invalid DOI: {value!r}")
    return raw.lower()

def resolve_doi(value: str, crossref, openalex) -> tuple[object, dict]:
    doi = normalize_doi(value)
    try:
        record = crossref.lookup_doi(doi)
        provider = crossref.name
    except ProviderNotFound:
        record = openalex.lookup_doi(doi)
        provider = openalex.name
    record.doi = normalize_doi(record.doi or doi)
    record.import_method = "doi"
    provenance = {
        "input_doi": value, "normalized_doi": doi, "provider": provider,
        "retrieved_at": utc_timestamp(), "provider_metadata": record.raw_metadata,
    }
    return record, provenance
