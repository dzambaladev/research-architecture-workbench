import json
import pytest
from raw.integrations import crossref, openalex
from raw.integrations.base import ProviderError, ProviderNotFound

def test_crossref_mapping(monkeypatch):
    monkeypatch.setattr(crossref, "request_json", lambda *a, **k: {"message": {
        "title": ["Paper"], "DOI": "10.1234/x", "author": [{"given": "Ada", "family": "Lovelace"}],
        "published-print": {"date-parts": [[2023]]}, "publisher": "Press"
    }})
    record = crossref.CrossrefAdapter().lookup_doi("10.1234/x")
    assert record.title == "Paper"
    assert record.authors == ["Ada Lovelace"]
    assert record.year == 2023
    assert record.raw_metadata["DOI"] == "10.1234/x"

def test_openalex_mapping(monkeypatch):
    monkeypatch.setattr(openalex, "request_json", lambda *a, **k: {
        "id": "https://openalex.org/W1", "title": "Paper", "doi": "https://doi.org/10.1234/x",
        "publication_year": 2022, "authorships": [{"author": {"display_name": "Grace Hopper"}}]
    })
    record = openalex.OpenAlexAdapter().lookup_doi("10.1234/x")
    assert record.title == "Paper"
    assert record.authors == ["Grace Hopper"]
    assert record.year == 2022

def test_http_error_types(monkeypatch):
    def fail(*args, **kwargs):
        raise ProviderNotFound("crossref", "missing", 404)
    monkeypatch.setattr(crossref, "request_json", fail)
    with pytest.raises(ProviderNotFound):
        crossref.CrossrefAdapter().lookup_doi("10.1234/x")
