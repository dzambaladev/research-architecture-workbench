# RAW Development Checkpoint

**Current phase:** RAW-1 — Core Data Model  
**Specification:** PROJECT_SPEC.md 0.1.0  
**Implementation design:** DATA_MODEL.md  
**Branch:** main

## Completed

- [x] Approved project specification committed.
- [x] RAW-1 data model design committed.
- [x] Pydantic models for all 15 domain object types.
- [x] Type-prefixed UUID identifiers.
- [x] Common metadata, provenance, and typed relation references.
- [x] Claim type and epistemic-status validation.
- [x] SQLite object and relation tables with foreign-key enforcement.
- [x] Transactional save, load, list, update, and delete operations.
- [x] Automated model and persistence tests committed.
- [x] README with local setup and minimal usage.

## Not yet accepted

- [ ] Execute the complete pytest suite in a Python 3.12+ environment.
- [ ] Fix any failures and rerun the suite.
- [ ] Confirm the RAW-1 acceptance criterion: all 15 object types can be created, saved, loaded, and validated; relation integrity tests pass.

## Current limitation

Test files are committed but have not yet been executed against the checked-in repository. RAW-1 remains **in progress** until the verification items above are completed. No RAW-2 work should begin before RAW-1 acceptance.

## Key implementation files

- `raw/models/base.py`
- `raw/models/entities.py`
- `raw/models/__init__.py`
- `raw/store.py`
- `tests/test_models.py`
- `tests/test_store.py`
