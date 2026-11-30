"""Evidence orchestration, referential validation, and corpus export."""
from __future__ import annotations
import csv
import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from raw.evidence.dedup import find_duplicate
from raw.evidence.doi import resolve_doi
from raw.evidence.importers import parse_bibtex, parse_csv
from raw.evidence.pdf import register_pdf, extract_pdf_pages
from raw.integrations.base import ProviderError, ProviderNotFound
from raw.models import Source, Evidence, Claim, Project

@dataclass
class ImportOutcome:
    status: str
    source_id: str | None = None
    title: str | None = None
    reason: str | None = None
    match_basis: str | None = None
    candidates: list[dict] | None = None

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _json_value(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)

class EvidenceService:
    def __init__(self, store, crossref=None, openalex=None, managed_pdf_dir: str | Path = ".raw/data/pdfs",
                 max_pdf_bytes: int = 50 * 1024 * 1024):
        self.store = store
        self.max_pdf_bytes = max_pdf_bytes
        if crossref is None or openalex is None:
            from raw.integrations import CrossrefAdapter, OpenAlexAdapter
            crossref = crossref or CrossrefAdapter()
            openalex = openalex or OpenAlexAdapter()
        self.crossref, self.openalex = crossref, openalex
        self.managed_pdf_dir = Path(managed_pdf_dir)

    def _import_record(self, record, provenance: dict | None = None) -> ImportOutcome:
        if not record.title or not record.title.strip():
            return ImportOutcome("invalid_input", title=record.title, reason="missing required title")
        decision = find_duplicate(record, self.store)
        incoming = {
            "input_kind": (provenance or {}).get("input_kind", record.import_method or "manual"),
            "import_method": record.import_method,
            "imported_at": _now(),
            "provider_metadata": record.raw_metadata,
            **(provenance or {}),
        }
        if decision.category == "possible_duplicate":
            return ImportOutcome("possible_duplicate", title=record.title,
                                 match_basis=decision.match_basis, candidates=decision.candidates)
        if decision.category == "exact":
            existing = decision.existing
            updates = {}
            for field in ("title", "authors", "year", "doi", "url", "publisher",
                          "publication_type", "abstract", "import_method"):
                current, new = getattr(existing, field), getattr(record, field)
                if (current is None or current == [] or current == "") and new not in (None, [], ""):
                    updates[field] = new
            prov = dict(existing.provenance or {})
            imports = list(prov.get("imports", []))
            imports.append(incoming)
            prov["imports"] = imports
            updates["provenance"] = prov
            saved = self.store.save(existing.model_copy(update=updates))
            return ImportOutcome("matched_existing", saved.id, saved.title, match_basis=decision.match_basis)
        source = Source(
            title=record.title, authors=record.authors, year=record.year, doi=record.doi,
            url=record.url, publisher=record.publisher, publication_type=record.publication_type,
            abstract=record.abstract, import_method=record.import_method or "manual",
            acquired_at=_now(), provenance={"imports": [incoming]},
        )
        saved = self.store.save(source)
        return ImportOutcome("imported", saved.id, saved.title)

    def import_records(self, records, provenance_items=None) -> list[ImportOutcome]:
        provenance_items = provenance_items or []
        outcomes = []
        for index, record in enumerate(records):
            provenance = provenance_items[index] if index < len(provenance_items) else {}
            try:
                outcomes.append(self._import_record(record, provenance))
            except Exception as exc:
                outcomes.append(ImportOutcome("validation_error", title=getattr(record, "title", None), reason=str(exc)))
        return outcomes

    def import_doi(self, value: str) -> ImportOutcome:
        try:
            record, provenance = resolve_doi(value, self.crossref, self.openalex)
            return self._import_record(record, provenance)
        except ProviderNotFound as exc:
            return ImportOutcome("not_found", reason=str(exc))
        except ProviderError as exc:
            return ImportOutcome("provider_error", reason=str(exc))
        except ValueError as exc:
            return ImportOutcome("invalid_input", reason=str(exc))

    def import_dois(self, values) -> list[ImportOutcome]:
        return [self.import_doi(value) for value in values]

    def search_publications(self, query: str, provider: str = "crossref", limit: int = 10,
                            project_id: str | None = None):
        if not query or not query.strip():
            raise ValueError("search query must not be empty")
        adapter = {"crossref": self.crossref, "openalex": self.openalex}.get(provider)
        if adapter is None:
            raise ValueError("provider must be crossref or openalex")
        records = adapter.search(query.strip(), limit=limit)
        if project_id:
            self.record_search(project_id, query.strip(), provider, limit, records)
        return records

    def record_search(self, project_id: str, query: str, provider: str, limit: int, records) -> Project:
        project = self.store.get(project_id)
        if not isinstance(project, Project):
            raise ValueError(f"{project_id} is not a Project")
        settings = dict(project.settings or {})
        history = list(settings.get("evidence_searches", []))
        history.append({
            "query": query, "provider": provider, "limit": limit,
            "searched_at": _now(), "result_count": len(records),
            "results": [{"title": item.title, "doi": item.doi,
                         "provider_record_id": item.raw_metadata.get("id") or item.raw_metadata.get("DOI")}
                        for item in records],
        })
        settings["evidence_searches"] = history
        return self.store.save(project.model_copy(update={"settings": settings}))

    def import_search_results(self, query: str, provider: str = "crossref", limit: int = 10,
                              project_id: str | None = None):
        records = self.search_publications(query, provider, limit, project_id)
        timestamp = _now()
        provenance = [
            {"input_kind": "provider_search", "provider": provider, "query": query,
             "retrieved_at": timestamp, "provider_metadata": record.raw_metadata}
            for record in records
        ]
        return self.import_records(records, provenance)

    def import_bibtex(self, source) -> tuple[list[ImportOutcome], list]:
        batch = parse_bibtex(source)
        return self.import_records(batch.records, batch.provenance), batch.issues

    def import_csv(self, source, column_mapping=None) -> tuple[list[ImportOutcome], list]:
        batch = parse_csv(source, column_mapping)
        return self.import_records(batch.records, batch.provenance), batch.issues

    def attach_pdf(self, source_id: str, path: str | Path) -> dict:
        source = self.store.get(source_id)
        if not isinstance(source, Source):
            raise ValueError(f"{source_id} is not a Source")
        result = register_pdf(path, self.managed_pdf_dir, self.max_pdf_bytes)
        duplicate = next((
            item for item in self.store.list_by_kind("source")
            if item.id != source.id and item.local_file_checksum == result["checksum"]
        ), None)
        if duplicate:
            return {"status": "matched_existing", "duplicate_source_id": duplicate.id,
                    "checksum": result["checksum"], "path": result["path"],
                    "relative_path": result["relative_path"], "page_count": result["page_count"]}
        if source.local_file_checksum and source.local_file_checksum != result["checksum"]:
            referenced = any(
                item.id != source.id and item.local_file_checksum == result["checksum"]
                for item in self.store.list_by_kind("source")
            )
            if not referenced:
                result["path"].unlink(missing_ok=True)
            raise ValueError("Source already has a different PDF; attach the new PDF to a separate Source")
        provenance = dict(source.provenance or {})
        attachments = list(provenance.get("pdf_attachments", []))
        attachment = {
            "attached_at": _now(), "sha256": result["checksum"],
            "managed_path": result["relative_path"], "page_count": result["page_count"],
            "original_filename": Path(path).name,
        }
        if not any(item.get("sha256") == result["checksum"] for item in attachments):
            attachments.append(attachment)
        provenance["pdf_attachments"] = attachments
        updated = source.model_copy(update={
            "local_file_path": str(Path(result["relative_path"])),
            "local_file_checksum": result["checksum"],
            "provenance": provenance,
        })
        self.store.save(updated)
        return result

    def extract_pages(self, source_id: str) -> list[dict]:
        source = self.store.get(source_id)
        if not isinstance(source, Source) or not source.local_file_path:
            raise ValueError("Source has no managed local PDF")
        root = self.managed_pdf_dir.resolve()
        path = (root / source.local_file_path).resolve()
        if root not in path.parents:
            raise ValueError("stored PDF path escapes the managed directory")
        return extract_pdf_pages(path)

    def create_evidence(self, source_id: str, text: str, evidence_type: str = "excerpt",
                        locator: str | None = None, context: str | None = None,
                        extraction_method: str = "manual") -> Evidence:
        source = self.store.get(source_id)
        if not isinstance(source, Source):
            raise ValueError(f"{source_id} is not a Source")
        evidence = Evidence(
            source_id=source_id, evidence_type=evidence_type, text=text,
            locator=locator, context=context, extracted_at=_now(),
            extraction_method=extraction_method,
            source_checksum=source.local_file_checksum,
            provenance={"created_at": _now(), "method": extraction_method,
                        "source_id": source_id, "source_checksum": source.local_file_checksum},
        )
        return self.store.save(evidence)

    def create_claim(self, statement: str, claim_type: str,
                     evidence_ids: list[str] | None = None,
                     epistemic_status: str = "unverified", created_by: str | None = None,
                     alternative_interpretations: list[str] | None = None) -> Claim:
        evidence_ids = evidence_ids or []
        for evidence_id in evidence_ids:
            entity = self.store.get(evidence_id)
            if not isinstance(entity, Evidence):
                raise ValueError(f"Claim reference is not Evidence: {evidence_id}")
        if not evidence_ids and epistemic_status != "unverified":
            raise ValueError("a Claim without Evidence must remain unverified")
        claim = Claim(
            statement=statement, claim_type=claim_type, epistemic_status=epistemic_status,
            evidence_ids=evidence_ids, created_by=created_by,
            alternative_interpretations=alternative_interpretations or [],
            provenance={"created_at": _now(), "method": "manual_or_api",
                        "evidence_ids": list(evidence_ids), "created_by": created_by},
        )
        return self.store.save(claim)

    def _entities(self) -> dict:
        return {kind: [entity.model_dump(mode="json") for entity in self.store.list_by_kind(kind)]
                for kind in ("source", "evidence", "claim")}

    def export_json(self) -> str:
        return json.dumps(self._entities(), ensure_ascii=False, indent=2, sort_keys=True)

    def export_csv(self, kind: str) -> str:
        if kind not in {"source", "evidence", "claim"}:
            raise ValueError("kind must be source, evidence, or claim")
        entities = self.store.list_by_kind(kind)
        fields = list(entities[0].model_dump(mode="json").keys()) if entities else []
        if not fields:
            fields = {
                "source": ["id", "created_at", "updated_at", "version", "status", "title", "authors", "year", "doi", "url", "publisher",
                           "publication_type", "abstract", "local_file_path", "acquired_at",
                           "import_method", "local_file_checksum", "provenance", "relations"],
                "evidence": ["id", "created_at", "updated_at", "version", "status", "source_id", "evidence_type", "text", "locator", "context",
                             "extracted_at", "extraction_method", "source_checksum", "provenance", "relations"],
                "claim": ["id", "created_at", "updated_at", "version", "status", "statement", "claim_type", "epistemic_status", "evidence_ids",
                          "created_by", "alternative_interpretations", "verification_comments",
                          "provenance", "relations"],
            }[kind]
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for entity in entities:
            row = entity.model_dump(mode="json")
            writer.writerow({key: _json_value(value) if isinstance(value, (dict, list)) else value
                             for key, value in row.items()})
        return output.getvalue()

    def export_markdown(self) -> str:
        data = self._entities()
        lines = ["# RAW Evidence Register", "", f"Generated: {_now()}", ""]
        for kind, title in (("source", "Sources"), ("evidence", "Evidence"), ("claim", "Claims")):
            lines.extend([f"## {title}", ""])
            for item in data[kind]:
                label = item.get("title") or item.get("statement") or item.get("text", "")[:100]
                lines.append(f"### {str(label).replace('|', '\\|')}")
                lines.append("")
                lines.append(f"- ID: `{item.get('id')}`")
                for key in ("doi", "source_id", "locator", "epistemic_status", "claim_type"):
                    if item.get(key) is not None:
                        lines.append(f"- {key}: {item[key]}")
                if item.get("text"):
                    lines.extend(["", str(item["text"]), ""])
                if item.get("provenance"):
                    lines.append(f"- Provenance: `{_json_value(item['provenance'])}`")
                lines.append("")
        return "\n".join(lines)
