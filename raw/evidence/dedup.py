"""Conservative and explainable publication identity matching."""
from __future__ import annotations
import re
import unicodedata
from dataclasses import dataclass
from raw.evidence.doi import normalize_doi

@dataclass
class DedupDecision:
    category: str
    existing: object | None = None
    match_basis: str | None = None
    candidates: list[dict] | None = None

def normalize_title(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "").casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", value)).strip()

def find_duplicate(record, store, pdf_checksum: str | None = None) -> DedupDecision:
    sources = store.list_by_kind("source")
    if record.doi:
        doi = normalize_doi(record.doi)
        for source in sources:
            if source.doi:
                try:
                    if normalize_doi(source.doi) == doi:
                        return DedupDecision("exact", source, "normalized_doi", [])
                except ValueError:
                    pass
    if pdf_checksum:
        for source in sources:
            if source.local_file_checksum and source.local_file_checksum.lower() == pdf_checksum.lower():
                return DedupDecision("exact", source, "pdf_sha256", [])
    title = normalize_title(record.title or "")
    possible = []
    if title:
        for source in sources:
            if record.doi and source.doi:
                try:
                    if normalize_doi(record.doi) != normalize_doi(source.doi):
                        continue
                except ValueError:
                    continue
            if normalize_title(source.title) == title and source.year == record.year:
                first_a = (source.authors or [""])[0].casefold()
                first_b = (record.authors or [""])[0].casefold()
                if first_a == first_b or not first_a or not first_b:
                    possible.append({"source_id": source.id, "title": source.title,
                                     "year": source.year, "match_basis": "normalized_title_year_first_author"})
    if possible:
        return DedupDecision("possible_duplicate", None, "normalized_title_year_first_author", possible)
    return DedupDecision("new", None, None, [])
