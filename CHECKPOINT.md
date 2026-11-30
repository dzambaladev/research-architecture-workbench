# RAW Development Checkpoint

**Current phase:** RAW-2 — Evidence Engine  
**Status:** ACCEPTED  
**Phase authorization:** Explicitly approved by user  
**Phase design:** [RAW2_DESIGN.md](RAW2_DESIGN.md)  
**Project specification:** PROJECT_SPEC.md 0.1.0 — APPROVED  
**Branch:** main

## Completed phases

- [x] RAW-0 — Project Foundation.
- [x] RAW-1 — Core Data Model accepted.
- [x] RAW-2 — Evidence Engine accepted.

## RAW-2 implementation

- [x] DOI normalization and batch import.
- [x] Crossref and OpenAlex adapters: DOI lookup and bibliographic search.
- [x] Provider errors distinguished from not-found responses.
- [x] Search query history, provider, limit, timestamp, and result identifiers persisted on Project when project-scoped search is requested.
- [x] BibTeX import with citation-key, entry-type, and raw-field provenance.
- [x] CSV import with canonical headers, aliases, custom mapping, and row-level provenance.
- [x] Conservative deduplication: exact normalized DOI; probable title/year/author matches require review; conflicting DOI values are not merged.
- [x] Local PDF validation, SHA-256, managed storage, duplicate-file reuse, and page-level text extraction.
- [x] PDF path traversal protection and prevention of silent replacement of a Source's existing PDF.
- [x] Evidence creation with Source reference validation and source checksum.
- [x] Claim creation with Evidence reference validation; unsupported Claims are not automatically promoted.
- [x] Provenance retained through SQLite persistence and reopen.
- [x] JSON, CSV, and Markdown corpus export.
- [x] Local data, database files, and secrets excluded through `.gitignore`.
- [x] README usage documentation updated.

## Acceptance

The RAW-2 acceptance criterion is met. Offline test fixtures cover DOI resolution using mocked providers, BibTeX, CSV, local PDF inputs, deduplication, Evidence/Claim creation, provenance, persistence, and export.

**GitHub Actions:** [RAW tests — successful](https://github.com/dzambaladev/research-architecture-workbench/actions/runs/46336633899)  
**Result:** **53 passed in 0.47s**  
**Runtime:** Python 3.12

All RAW-1 tests remain green. No live provider API is required for the automated test suite.

## Boundaries

- RAW-2 is complete.
- RAW-3 — Architecture Model — is **not authorized** and must not begin without a separate explicit approval.
- No UI, LLM orchestration, architecture generation, or operator execution was added in RAW-2.

## Next step

Wait for explicit authorization before starting RAW-3.
