# RAW Development Checkpoint

**Current phase:** RAW-2 — Evidence Engine  
**Phase authorization:** APPROVED by user  
**Phase design:** [RAW2_DESIGN.md](RAW2_DESIGN.md)  
**Design status:** COMMITTED  
**Implementation status:** NOT STARTED  
**Project specification:** PROJECT_SPEC.md 0.1.0 — APPROVED  
**Branch:** main

## Completed

- [x] RAW-0 — Project Foundation.
- [x] RAW-1 — Core Data Model accepted.
- [x] Pydantic models for all 15 domain object types.
- [x] SQLite persistence and relation integrity.
- [x] RAW-1 automated test suite: 26 passed on Python 3.12.
- [x] RAW-2 authorized by user.
- [x] RAW-2 execution design committed in `RAW2_DESIGN.md`.
- [x] Corrected PROJECT_SPEC.md status metadata to reflect its prior explicit approval.

## RAW-2 scope

- DOI import and DOI normalization.
- BibTeX and CSV import.
- OpenAlex and Crossref adapters.
- Conservative deduplication.
- Local PDF management and page-level text extraction.
- Evidence and Claim creation with referential validation.
- Provenance preservation.
- JSON, CSV, and Markdown export.

## RAW-2 implementation checklist

- [ ] Normalized publication record and adapter contract.
- [ ] Crossref and OpenAlex adapters with mocked tests.
- [ ] DOI, BibTeX, and CSV import workflows.
- [ ] Conservative deduplication.
- [ ] Local PDF management and page extraction.
- [ ] Evidence/Claim service validation and provenance.
- [ ] JSON, CSV, and Markdown export.
- [ ] Full test suite and GitHub Actions pass.
- [ ] README and checkpoint updated after verification.

## Acceptance

A deterministic offline test corpus containing DOI, BibTeX, CSV, and local PDF inputs must be importable, deduplicated, reviewed, represented as Sources/Evidence/Claims, persisted, and exported without loss of provenance. All RAW-1 tests must remain green.

RAW-3 is not authorized and must not begin as part of RAW-2.

## Previous verification

- RAW-1 workflow: https://github.com/dzambaladev/research-architecture-workbench/actions/runs/46329777108
- Result: success
- Runtime: Python 3.12
