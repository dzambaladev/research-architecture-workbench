import pytest
from raw.evidence.service import EvidenceService
from raw.integrations.base import PublicationRecord, ProviderNotFound
from raw.models import Source, Claim, Project
from raw.store import SQLiteStore

class FakeProvider:
    name = "fake"
    def __init__(self, record=None, error=None):
        self.record, self.error = record, error
    def lookup_doi(self, doi):
        if self.error: raise self.error
        return self.record
    def search(self, query, limit=10):
        return []

def test_import_doi_and_exact_dedup_preserve_identity_and_existing_metadata():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(PublicationRecord(title="Paper", doi="10.1234/x", publisher="Existing")),
                              FakeProvider())
    first = service.import_doi("10.1234/x")
    assert first.status == "imported"
    source = store.get(first.source_id)
    service.crossref.record = PublicationRecord(title="New title", doi="10.1234/X", publisher="Overwrite")
    second = service.import_doi("10.1234/X")
    assert second.status == "matched_existing"
    restored = store.get(first.source_id)
    assert second.source_id == first.source_id
    assert restored.title == "Paper"
    assert restored.publisher == "Existing"
    assert len(restored.provenance["imports"]) == 2
    store.close()

def test_possible_duplicate_is_not_auto_merged():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(), FakeProvider())
    source = store.save(Source(title="Same Paper", year=2020, authors=["A Author"]))
    result = service.import_records([PublicationRecord(title="Same Paper", year=2020, authors=["A Author"])])[0]
    assert result.status == "possible_duplicate"
    assert result.source_id is None
    assert result.candidates[0]["source_id"] == source.id
    store.close()

def test_evidence_and_claim_references_are_validated():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(), FakeProvider())
    with pytest.raises(KeyError):
        service.create_evidence("src_" + "a"*32, "quote")
    source = store.save(Source(title="Source"))
    evidence = service.create_evidence(source.id, "A quoted excerpt", locator="page:2")
    claim = service.create_claim("The paper states X", "descriptive", [evidence.id])
    assert claim.evidence_ids == [evidence.id]
    with pytest.raises(KeyError):
        service.create_claim("Unsupported", "descriptive", ["evd_" + "f"*32])
    with pytest.raises(ValueError):
        service.create_claim("Overstated", "hypothesis", [], epistemic_status="supported")
    hypothesis = service.create_claim("Open question", "hypothesis")
    assert hypothesis.epistemic_status == "unverified"
    store.close()

def test_claim_without_evidence_cannot_be_marked_supported():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(), FakeProvider())
    with pytest.raises(ValueError):
        service.create_claim("No source", "interpretive", epistemic_status="supported")
    store.close()

def test_exports_keep_provenance():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(), FakeProvider())
    source = store.save(Source(title="Exported", provenance={"origin": "test"}))
    evidence = service.create_evidence(source.id, "Excerpt")
    service.create_claim("A hypothesis", "hypothesis")
    payload = service.export_json()
    assert '"origin": "test"' in payload
    assert evidence.id in payload
    assert "## Sources" in service.export_markdown()
    assert "provenance" in service.export_csv("source")
    store.close()

def test_search_results_can_be_imported_with_query_provenance():
    store = SQLiteStore()
    provider = FakeProvider()
    provider.search = lambda query, limit=10: [
        PublicationRecord(title="Found paper", doi="10.1234/search", raw_metadata={"id": "provider-1"})
    ]
    service = EvidenceService(store, provider, FakeProvider())
    outcomes = service.import_search_results("formal synthesis", provider="crossref", limit=5)
    assert outcomes[0].status == "imported"
    source = store.get(outcomes[0].source_id)
    entry = source.provenance["imports"][0]
    assert entry["query"] == "formal synthesis"
    assert entry["provider"] == "crossref"
    assert entry["provider_metadata"]["id"] == "provider-1"
    store.close()

def test_search_query_and_parameters_are_recorded_on_project():
    store = SQLiteStore()
    provider = FakeProvider()
    provider.search = lambda query, limit=10: [
        PublicationRecord(title="A paper", doi="10.1234/a", raw_metadata={"id": "W1"})
    ]
    project = store.save(Project(name="FGSA"))
    service = EvidenceService(store, provider, FakeProvider())
    results = service.search_publications("formal methods", "crossref", 7, project.id)
    assert len(results) == 1
    restored = store.get(project.id)
    search = restored.settings["evidence_searches"][0]
    assert search["query"] == "formal methods"
    assert search["limit"] == 7
    assert search["result_count"] == 1
    assert search["results"][0]["provider_record_id"] == "W1"
    store.close()

def test_different_dois_are_not_reported_as_possible_duplicate():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(), FakeProvider())
    store.save(Source(title="Same title", year=2020, authors=["A Author"], doi="10.1234/one"))
    result = service.import_records([
        PublicationRecord(title="Same title", year=2020, authors=["A Author"], doi="10.1234/two")
    ])[0]
    assert result.status == "imported"
    store.close()

def test_bibtex_and_csv_import_flows_persist_provenance():
    store = SQLiteStore()
    service = EvidenceService(store, FakeProvider(), FakeProvider())
    bibtex = """@article{bib1, title={BibTeX Paper}, author={Ada Lovelace}, year={2024}}"""
    bib_outcomes, bib_issues = service.import_bibtex(bibtex)
    csv_outcomes, csv_issues = service.import_csv(
        "title,authors,year\\nCSV Paper,Grace Hopper,2023"
    )
    assert not bib_issues and bib_outcomes[0].status == "imported"
    assert not csv_issues and csv_outcomes[0].status == "imported"
    bib_source = store.get(bib_outcomes[0].source_id)
    csv_source = store.get(csv_outcomes[0].source_id)
    assert bib_source.provenance["imports"][0]["citation_key"] == "bib1"
    assert csv_source.provenance["imports"][0]["row_number"] == 2
    store.close()
