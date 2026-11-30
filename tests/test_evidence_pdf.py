import fitz
import pytest
from raw.evidence.pdf import register_pdf, extract_pdf_pages
from raw.evidence.service import EvidenceService
from raw.integrations.base import PublicationRecord
from raw.models import Source
from raw.store import SQLiteStore

class EmptyProvider:
    name = "empty"
    def lookup_doi(self, doi): raise RuntimeError("unused")
    def search(self, query, limit=10): return []

def test_pdf_register_checksum_extract_and_evidence(tmp_path):
    original = tmp_path / "input.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "RAW evidence page text")
    doc.save(original)
    doc.close()

    store = SQLiteStore()
    source = store.save(Source(title="PDF source"))
    service = EvidenceService(store, EmptyProvider(), EmptyProvider(), tmp_path / "managed")
    result = service.attach_pdf(source.id, original)
    assert len(result["checksum"]) == 64
    pages = service.extract_pages(source.id)
    assert pages[0]["page"] == 1
    assert "RAW evidence page text" in pages[0]["text"]
    evidence = service.create_evidence(source.id, pages[0]["text"], locator="page:1",
                                       extraction_method="pymupdf")
    assert evidence.source_checksum == result["checksum"]
    store.close()

def test_identical_pdf_bytes_use_same_managed_copy(tmp_path):
    original = tmp_path / "input.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(original)
    doc.close()
    result1 = register_pdf(original, tmp_path / "managed")
    result2 = register_pdf(original, tmp_path / "managed")
    assert result1["checksum"] == result2["checksum"]
    assert result1["path"] == result2["path"]

def test_different_pdf_cannot_silently_replace_source_attachment(tmp_path):
    def make_pdf(path, text):
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), text)
        doc.save(path)
        doc.close()
    first, second = tmp_path / "first.pdf", tmp_path / "second.pdf"
    make_pdf(first, "First document")
    make_pdf(second, "Second document")
    store = SQLiteStore()
    source = store.save(Source(title="One source"))
    service = EvidenceService(store, EmptyProvider(), EmptyProvider(), tmp_path / "managed")
    attached = service.attach_pdf(source.id, first)
    with pytest.raises(ValueError, match="different PDF"):
        service.attach_pdf(source.id, second)
    assert store.get(source.id).local_file_checksum == attached["checksum"]
    store.close()

def test_extract_pages_rejects_path_traversal(tmp_path):
    store = SQLiteStore()
    source = store.save(Source(title="Unsafe", local_file_path="../../outside.pdf"))
    service = EvidenceService(store, EmptyProvider(), EmptyProvider(), tmp_path / "managed")
    with pytest.raises(ValueError, match="escapes"):
        service.extract_pages(source.id)
    store.close()

def test_pdf_checksum_reuses_existing_source_identity(tmp_path):
    original = tmp_path / "shared.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Same publication file")
    doc.save(original)
    doc.close()
    store = SQLiteStore()
    first = store.save(Source(title="First metadata record"))
    second = store.save(Source(title="Second metadata record"))
    service = EvidenceService(store, EmptyProvider(), EmptyProvider(), tmp_path / "managed")
    attached = service.attach_pdf(first.id, original)
    duplicate = service.attach_pdf(second.id, original)
    assert duplicate["status"] == "matched_existing"
    assert duplicate["duplicate_source_id"] == first.id
    assert store.get(second.id).local_file_checksum is None
    assert store.get(first.id).local_file_checksum == attached["checksum"]
    store.close()
