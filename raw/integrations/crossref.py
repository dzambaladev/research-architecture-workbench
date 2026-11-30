"""Crossref REST adapter."""
from urllib.parse import quote, urlencode
from raw.integrations.base import ProviderAdapter, PublicationRecord, ProviderError, ProviderNotFound, request_json

def _record(item: dict) -> PublicationRecord:
    title = (item.get("title") or [None])[0]
    authors = []
    for author in item.get("author") or []:
        name = " ".join(x for x in [author.get("given"), author.get("family")] if x).strip()
        if name:
            authors.append(name)
    date_parts = (item.get("published-print") or item.get("published-online") or item.get("created") or {}).get("date-parts") or []
    year = date_parts[0][0] if date_parts and date_parts[0] else None
    try: year = int(year) if year is not None else None
    except (TypeError, ValueError): year = None
    return PublicationRecord(
        title=title, authors=authors, year=year, doi=item.get("DOI"),
        url=item.get("URL"), publisher=item.get("publisher"),
        publication_type=item.get("type"), abstract=item.get("abstract"),
        import_method="crossref", raw_metadata=item,
    )

class CrossrefAdapter(ProviderAdapter):
    name = "crossref"
    base_url = "https://api.crossref.org"
    def lookup_doi(self, doi: str) -> PublicationRecord:
        payload = request_json(f"{self.base_url}/works/{quote(doi, safe='')}", self.name)
        item = payload.get("message")
        if not isinstance(item, dict):
            raise ProviderError(self.name, "missing message object")
        return _record(item)
    def search(self, query: str, limit: int = 10) -> list[PublicationRecord]:
        params = urlencode({"query.bibliographic": query, "rows": max(1, min(limit, 100))})
        payload = request_json(f"{self.base_url}/works?{params}", self.name)
        items = (payload.get("message") or {}).get("items")
        if not isinstance(items, list):
            raise ProviderError(self.name, "missing items list")
        return [_record(x) for x in items if isinstance(x, dict)]
