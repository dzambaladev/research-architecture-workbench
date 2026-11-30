"""OpenAlex Works API adapter."""
from urllib.parse import quote, urlencode
from raw.integrations.base import ProviderAdapter, PublicationRecord, ProviderError, request_json

def _record(item: dict) -> PublicationRecord:
    authors = []
    for authorship in item.get("authorships") or []:
        author = (authorship.get("author") or {}).get("display_name")
        if author: authors.append(author)
    year = item.get("publication_year")
    try: year = int(year) if year is not None else None
    except (TypeError, ValueError): year = None
    doi = item.get("doi")
    return PublicationRecord(
        title=item.get("title"), authors=authors, year=year, doi=doi,
        url=item.get("doi") or item.get("id"),
        publisher=(item.get("primary_location") or {}).get("source", {}).get("display_name"),
        publication_type=item.get("type"), abstract=None,
        import_method="openalex", raw_metadata=item,
    )

class OpenAlexAdapter(ProviderAdapter):
    name = "openalex"
    base_url = "https://api.openalex.org"
    def lookup_doi(self, doi: str) -> PublicationRecord:
        url = f"{self.base_url}/works/https://doi.org/{quote(doi, safe='/')}"
        payload = request_json(url, self.name)
        if not payload.get("id"):
            raise ProviderError(self.name, "missing work identifier")
        return _record(payload)
    def search(self, query: str, limit: int = 10) -> list[PublicationRecord]:
        params = urlencode({"search": query, "per-page": max(1, min(limit, 100))})
        payload = request_json(f"{self.base_url}/works?{params}", self.name)
        items = payload.get("results")
        if not isinstance(items, list):
            raise ProviderError(self.name, "missing results list")
        return [_record(x) for x in items if isinstance(x, dict)]
