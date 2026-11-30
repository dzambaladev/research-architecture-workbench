"""Offline BibTeX and CSV importers."""
from __future__ import annotations
import csv
import io
from dataclasses import dataclass, field
from pathlib import Path
from raw.evidence.doi import normalize_doi
from raw.integrations.base import PublicationRecord

@dataclass
class ImportIssue:
    item: str
    reason: str

@dataclass
class ImportBatch:
    records: list[PublicationRecord] = field(default_factory=list)
    provenance: list[dict] = field(default_factory=list)
    issues: list[ImportIssue] = field(default_factory=list)

def _year(value):
    try:
        digits = "".join(ch for ch in str(value or "") if ch.isdigit())
        return int(digits[:4]) if len(digits) >= 4 else None
    except (TypeError, ValueError):
        return None

def _authors(value):
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    return [x.strip() for x in str(value or "").split(" and ") if x.strip()]

def _make_record(row: dict, method: str, raw: dict) -> PublicationRecord:
    title = row.get("title")
    if isinstance(title, list):
        title = title[0] if title else None
    title = str(title).strip() if title else None
    if not title:
        raise ValueError("missing required title")
    doi = row.get("doi")
    if doi:
        doi = normalize_doi(str(doi))
    authors = _authors(row.get("author") or row.get("authors"))
    return PublicationRecord(
        title=title, authors=authors, year=_year(row.get("year") or row.get("date")),
        doi=doi, url=row.get("url"), publisher=row.get("publisher") or row.get("journal"),
        publication_type=row.get("ENTRYTYPE") or row.get("type"),
        abstract=row.get("abstract"), import_method=method, raw_metadata=raw,
    )

def parse_bibtex(source: str | Path) -> ImportBatch:
    try:
        import bibtexparser
    except ImportError as exc:
        raise RuntimeError("Install RAW with the 'bibtexparser' dependency") from exc
    if isinstance(source, Path) or (isinstance(source, str) and "\n" not in source and Path(source).exists()):
        path = Path(source)
        content = path.read_text(encoding="utf-8")
        filename = path.name
    else:
        content, filename = str(source), "<string>"
    batch = ImportBatch()
    try:
        database = bibtexparser.loads(content)
    except Exception as exc:
        batch.issues.append(ImportIssue(filename, f"BibTeX parse error: {exc}"))
        return batch
    for index, entry in enumerate(database.entries, start=1):
        key = entry.get("ID", f"entry-{index}")
        try:
            record = _make_record(entry, "bibtex", entry.copy())
            batch.records.append(record)
            batch.provenance.append({"input_kind": "bibtex", "filename": filename,
                                     "citation_key": key, "entry_type": entry.get("ENTRYTYPE")})
        except Exception as exc:
            batch.issues.append(ImportIssue(str(key), str(exc)))
    return batch

def parse_csv(source: str | Path, column_mapping: dict[str, str] | None = None) -> ImportBatch:
    if isinstance(source, Path) or (isinstance(source, str) and "\n" not in source and Path(source).exists()):
        path = Path(source)
        content = path.read_text(encoding="utf-8-sig")
        filename = path.name
    else:
        content, filename = str(source), "<string>"
    batch = ImportBatch()
    mapping = {k.lower(): v for k, v in (column_mapping or {}).items()}
    aliases = {
        "title": "title", "article title": "title",
        "author": "authors", "authors": "authors",
        "year": "year", "publication year": "year",
        "doi": "doi", "url": "url", "publisher": "publisher",
        "abstract": "abstract", "type": "publication_type",
        "publication_type": "publication_type",
    }
    try:
        reader = csv.DictReader(io.StringIO(content))
        if not reader.fieldnames:
            raise ValueError("CSV requires a header row")
        for row_number, row in enumerate(reader, start=2):
            normalized = {}
            for key, value in row.items():
                if key is None: continue
                target = mapping.get(key.lower().strip(), aliases.get(key.lower().strip()))
                if target: normalized[target] = value
            try:
                record = _make_record(normalized, "csv", dict(row))
                batch.records.append(record)
                batch.provenance.append({"input_kind": "csv", "filename": filename,
                                         "row_number": row_number, "original_row": dict(row)})
            except Exception as exc:
                batch.issues.append(ImportIssue(str(row_number), str(exc)))
    except Exception as exc:
        batch.issues.append(ImportIssue(filename, f"CSV parse error: {exc}"))
    return batch
