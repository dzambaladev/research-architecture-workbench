"""External metadata provider adapters."""
from raw.integrations.base import PublicationRecord, ProviderError, ProviderNotFound
from raw.integrations.crossref import CrossrefAdapter
from raw.integrations.openalex import OpenAlexAdapter

__all__ = ["PublicationRecord", "ProviderError", "ProviderNotFound", "CrossrefAdapter", "OpenAlexAdapter"]
