import fitz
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
