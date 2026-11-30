import pytest
from raw.evidence.doi import normalize_doi, resolve_doi
from raw.integrations.base import ProviderNotFound, ProviderError, PublicationRecord

def test_normalize_doi_forms():
    expected = "10.1234/example.abc"
    assert normalize_doi("10.1234/Example.ABC") == expected
    assert normalize_doi("doi:10.1234/Example.ABC") == expected
    assert normalize_doi("https://doi.org/10.1234/Example.ABC?x=1#part") == expected

@pytest.mark.parametrize("value", ["", "https://example.com/10.1234/a", "not-a-doi", "10.12/a"])
def test_invalid_doi_rejected(value):
    with pytest.raises(ValueError):
        normalize_doi(value)

class Fake:
    name = "fake"
    def __init__(self, result=None, error=None):
        self.result, self.error = result, error
    def lookup_doi(self, doi):
        if self.error: raise self.error
        return self.result

def test_doi_falls_back_to_openalex_only_when_crossref_not_found():
    crossref = Fake(error=ProviderNotFound("crossref", "missing", 404))
    openalex = Fake(PublicationRecord(title="A paper", doi="10.1234/X"))
    record, provenance = resolve_doi("10.1234/x", crossref, openalex)
    assert record.doi == "10.1234/x"
    assert provenance["provider"] == "fake"

def test_doi_provider_failure_is_not_relabelled_not_found():
    crossref = Fake(error=ProviderError("crossref", "timeout"))
    with pytest.raises(ProviderError):
        resolve_doi("10.1234/x", crossref, Fake())
