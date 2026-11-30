# RAW-2 — Evidence Engine
## RAW2_DESIGN.md

**Project specification:** PROJECT_SPEC.md 0.1.0  
**Phase:** RAW-2 — Evidence Engine  
**Status:** Execution design  
**Branch:** main

---

## 1. Purpose

Implement the Evidence & Discovery capabilities explicitly assigned to RAW-2 in PROJECT_SPEC.md:

- DOI import;
- BibTeX and CSV import;
- OpenAlex and Crossref adapters;
- publication deduplication;
- local PDF attachment and text extraction;
- creation and persistence of Evidence and Claims;
- provenance preservation.

The phase must make a test corpus importable, reviewable, and exportable without losing source provenance.

This document narrows implementation details. It does not add a new product phase or expand the approved MVP.

## 2. Non-goals

RAW-2 does not implement:

- Streamlit or another UI;
- LLM-based extraction or autonomous claim generation;
- autonomous scientific assessment or automatic promotion of Claims to `supported`;
- a general web crawler or closed-database search;
- remote downloading of arbitrary full-text PDFs;
- vector search, embeddings, or a vector database;
- architecture graphs, operators, candidate generation, or experiment evaluation;
- cloud services or multi-user features.

Human review remains responsible for deciding whether extracted material supports a Claim.

## 3. Existing model compatibility

Reuse RAW-1 entities and SQLiteStore:

- `Source`: bibliographic metadata, DOI/URL, import method, acquisition time, managed PDF path, SHA-256 checksum;
- `Evidence`: source ID, excerpt, evidence type, locator, context, extraction method, source checksum;
- `Claim`: statement, claim type, epistemic status, Evidence IDs, creator, alternatives, verification comments.

No new domain entity is introduced in RAW-2. No breaking change to the common entity contract or SQLite object/relation schema is permitted.

All cross-object references must be validated by the Evidence service before persistence:
- Evidence.source_id must resolve to a stored Source;
- each Claim.evidence_ids entry must resolve to a stored Evidence;
- an Evidence must not silently point to a missing or different Source.

The service must preserve the existing Claim rule: a hypothesis may have no Evidence and remains explicitly a hypothesis. An Evidence record is source material, not a truth guarantee.

## 4. Module boundaries

Implement the following modules, keeping network access, parsing, file handling, and persistence separate:

```text
raw/
  evidence/
    __init__.py
    doi.py
    importers.py
    dedup.py
    pdf.py
    service.py
  integrations/
    __init__.py
    base.py
    crossref.py
    openalex.py
```

Responsibilities:

- `integrations/base.py`: small adapter contract and normalized publication record.
- `integrations/crossref.py`: Crossref DOI lookup and bibliographic search.
- `integrations/openalex.py`: OpenAlex DOI lookup and bibliographic search.
- `evidence/doi.py`: DOI normalization, resolution order, and batch DOI workflow.
- `evidence/importers.py`: BibTeX and CSV parsing into normalized publication records.
- `evidence/dedup.py`: deterministic identity matching and duplicate-candidate reporting.
- `evidence/pdf.py`: safe local PDF registration, checksum, managed copy, page text extraction.
- `evidence/service.py`: orchestration and validated Source/Evidence/Claim persistence.

The modules must be callable from Python without a UI.

## 5. Normalized publication record

Adapters and importers return one internal normalized record with optional fields corresponding only to existing Source fields:

- title;
- authors;
- year;
- DOI;
- URL;
- publisher;
- publication_type;
- abstract;
- import_method;
- raw_metadata.

Missing values remain absent/None. Do not fabricate authors, dates, abstracts, publishers, or identifiers. Preserve the original provider/importer payload in Source.provenance (or a clearly namespaced subfield) so that normalization is auditable.

The normalized record is an internal transport structure, not a new persisted domain entity.

## 6. Import behavior

### 6.1 DOI

- Accept a single DOI or a batch.
- Normalize common DOI forms: bare DOI, `doi:` prefix, and DOI resolver URL.
- Remove surrounding whitespace and resolver URL query/fragment; compare normalized DOI case-insensitively.
- Reject strings that do not have a DOI-shaped identifier; do not silently reinterpret arbitrary URLs as DOIs.
- Resolve through Crossref first, then OpenAlex if Crossref has no matching record or returns a not-found response.
- Preserve which adapter supplied the result, retrieval timestamp, normalized DOI, and raw response metadata.
- Network failure is distinct from not-found. A timeout or server error must not be reported as a confirmed absence.
- Batch processing returns a per-DOI outcome; one failure must not discard successful records.

### 6.2 BibTeX

- Parse UTF-8 BibTeX files and strings.
- Preserve entry type, citation key, and unrecognized fields in provenance/raw metadata.
- Map common fields to Source fields without inventing missing data.
- Invalid entries produce structured import errors; valid entries in the same file remain importable.
- DOI values pass through the common DOI normalizer.

### 6.3 CSV

- Support UTF-8 CSV with a header row.
- Document a canonical header set matching Source fields.
- Support a small explicit alias map for common bibliographic headers (for example, `author`/`authors`, `date`/`year`, `journal`/`publisher` where semantics are unambiguous).
- Allow caller-supplied column mapping for other schemas.
- Preserve the original row and source filename/row number in provenance.
- Invalid rows are reported individually; valid rows remain importable.
- Do not infer that a journal name is a publisher unless the configured mapping explicitly says so.

### 6.4 OpenAlex and Crossref discovery

Each adapter exposes:
- lookup by DOI;
- search by bibliographic query;
- normalized results;
- raw provider metadata;
- explicit provider identity.

Search queries, provider, limit, timestamp, result count, and compact result identifiers are recorded in the associated Project.settings evidence-search history when a project ID is supplied.

Use public documented endpoints only. HTTP requests must have a finite timeout and an identifiable User-Agent. Handle 404/not-found, rate limiting, server errors, malformed responses, and transport failures distinctly. Tests must use mocked HTTP responses and must not depend on live API availability.

No API key is required for the baseline adapter. Optional provider credentials or email settings must be configuration, never committed secrets.

## 7. Deduplication and identity policy

Deduplication must be conservative and explainable.

Match precedence:

1. **Exact normalized DOI** — strong identity match; reuse the existing Source.
2. **Exact local PDF SHA-256** — strong file-identity match; do not create a second attachment record for identical bytes.
3. **Normalized title + year + first author** — possible duplicate only; return a review candidate, do not auto-merge.

Normalization may standardize whitespace, case, and Unicode compatibility; it must not remove meaningful title words or collapse distinct editions.

When an exact DOI match is found:
- retain the existing Source ID;
- preserve the incoming record as an import/provenance event or append-only provenance entry;
- fill only fields that are currently missing;
- do not overwrite populated metadata silently.

When a possible duplicate is found:
- preserve the incoming record and report the candidate pair and matching features;
- require explicit caller decision before merging.

The deduplication API must return the match basis and confidence category, not only a boolean.

## 8. Local PDF handling

- Accept a local PDF path supplied by the user/caller; no arbitrary remote PDF downloader.
- Verify that the file exists, is a readable PDF, and is within a documented configurable size limit.
- Compute SHA-256 from the original bytes.
- Copy the file into a managed project data directory (default: `.raw/data/pdfs/`, configurable by the caller) using a deterministic, non-user-controlled filename derived from its checksum.
- Store a project-relative managed path and checksum in Source.local_file_path and Source.local_file_checksum.
- Do not delete or modify the user's original file.
- Identical bytes must not be copied repeatedly.
- A Source has one active PDF attachment in RAW-2; replacing it with different bytes is rejected rather than silently losing the prior locator. Attachment history is retained in provenance.
- Stored relative paths are resolved and checked to remain inside the managed directory before extraction.
- Extract text page by page using PyMuPDF. Keep page numbers as 1-based locators.
- Text extraction returns page text for review; it does not automatically create Claims or assert that extracted text is evidence for a particular proposition.
- Evidence creation records the selected excerpt, page locator, extraction method, and source checksum.
- A scanned/image-only page may yield empty or negligible text. Report this explicitly; OCR is outside RAW-2.

PDF paths must be handled defensively: reject path traversal in managed filenames, do not trust a PDF's embedded filename, and never execute embedded content.

## 9. Evidence and Claim service

Provide explicit service operations to:

- search publications and optionally persist search history on Project;
- import normalized publication records;
- import DOI/BibTeX/CSV batches;
- attach a local PDF to a Source;
- retrieve extracted page text;
- create Evidence from a selected excerpt and locator;
- create Claims with zero or more Evidence references;
- list Sources, Evidence, and Claims for export.

Validation rules:
- Evidence cannot be persisted without an existing Source.
- Claim evidence references must all resolve to Evidence objects.
- a Claims without Evidence may be stored only with epistemic status `unverified`. A hypothesis may be stored without Evidence as explicitly stated in PROJECT_SPEC.md. The service never marks a Claim `supported` merely because Evidence references exist.
- the service does not infer epistemic status from the mere presence or count of Evidence.
- Source, Evidence, and Claim provenance records origin, method, timestamp, and relevant source/file checksum where available.

The existing Pydantic model remains the source of field-level validation. The service adds referential and workflow validation without weakening the model.

## 10. Provenance contract

At minimum preserve:

**Source provenance**
- import method and input kind;
- importer/adapter name and version;
- retrieval/import timestamp (UTC);
- original DOI/input identifier;
- provider record identifier where available;
- raw provider metadata or original BibTeX entry/CSV row;
- deduplication decision and match basis, if applicable.

**Evidence provenance**
- Source ID;
- extraction method and version;
- creation timestamp;
- source checksum;
- page/section locator;
- selected excerpt and surrounding context as stored in Evidence fields.

**Claim provenance**
- creation method (manual/API);
- creation timestamp;
- creator label if supplied;
- referenced Evidence IDs;
- no implied model-generated verification.

Provenance is append-preserving: new imports must not erase the record of earlier imports.

## 11. Export

Provide deterministic JSON, CSV, and Markdown export for the RAW-2 corpus (Sources, Evidence, Claims), including identifiers, relations/references, statuses, and provenance. JSON is the lossless interchange format. CSV is a tabular convenience export; nested values must be serialized as JSON strings rather than discarded. Markdown is a readable research register, not a lossless interchange format.

Exports must be generated from persisted records and be reproducible for unchanged data. Exporting does not mutate stored entities.

## 12. Error model

Use structured per-item outcomes for batch operations:
- imported;
- matched_existing;
- possible_duplicate;
- invalid_input;
- not_found;
- provider_error;
- parse_error;
- file_error;
- validation_error.

Errors must identify the input item and reason. A batch continues after an item-level failure where safe. A database transaction failure must not leave a partially written Source/Evidence/Claim object.

Do not convert provider errors into empty search results or not-found outcomes.

## 13. Dependencies

Keep HTTP access on the Python standard library to avoid a runtime HTTP dependency.

Add only:
- `bibtexparser>=1.4,<2` for BibTeX parsing;
- `PyMuPDF>=1.24,<2` for local PDF text extraction.

Retain Pydantic and pytest already present. Do not add a framework, ORM, queue, database, or LLM dependency.

## 14. Test and acceptance plan

All tests must run offline; API calls are mocked and PDF fixtures are local.

Required tests:

1. DOI normalization for bare DOI, resolver URL, `doi:` prefix, invalid input, case and query/fragment handling.
2. DOI resolution success through Crossref and OpenAlex fallback.
3. Provider not-found is distinct from timeout, rate limit, and server error.
4. OpenAlex/Crossref mapping preserves provider IDs and raw metadata.
5. BibTeX imports valid entries, preserves keys/types/unknown fields, and reports malformed entries without losing valid entries.
6. CSV canonical headers, aliases, custom mapping, malformed rows, and row-level provenance.
7. Exact DOI deduplication reuses identity and does not overwrite populated fields.
8. Exact PDF checksum detection.
9. Possible duplicate candidate is reported but not auto-merged.
10. PDF validation, checksum, managed copy, duplicate attachment behavior, page extraction, and 1-based locator.
11. Empty/scanned page is reported without fabricating text.
12. Evidence rejects missing Source references.
13. Claim rejects missing Evidence references; hypothesis without Evidence remains valid.
14. Evidence/Claim provenance survives SQLite round-trip and reopen.
15. Batch imports preserve successful items when another item fails.
16. JSON and CSV exports preserve all RAW-2 fields and provenance.
17. Full existing RAW-1 test suite remains green.

**Acceptance criterion:** a deterministic offline test corpus containing DOI, BibTeX, CSV, and local PDF inputs can be imported, deduplicated, reviewed, represented as Sources/Evidence/Claims, persisted, and exported without loss of provenance. Existing RAW-1 behavior remains compatible.

---

## 15. Implementation sequence

1. Add normalized publication record and adapter contracts.
2. Implement Crossref and OpenAlex adapters with mocked tests.
3. Implement DOI, BibTeX, and CSV import workflows.
4. Implement conservative deduplication.
5. Implement local PDF management and page extraction.
6. Implement Evidence/Claim service validation and provenance.
7. Implement JSON/CSV export.
8. Run the full test suite and GitHub Actions.
9. Update README and CHECKPOINT only after verification.

No RAW-3 work may begin as part of RAW-2.
