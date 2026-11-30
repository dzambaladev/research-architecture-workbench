# Research Architecture Workbench (RAW)

RAW is a local research workbench for designing, formalizing, comparing, and experimentally testing architectures that combine generative systems with formal mechanisms.

## Current implementation status

- Project specification: [PROJECT_SPEC.md](PROJECT_SPEC.md)
- Core data model and implementation contract: [DATA_MODEL.md](DATA_MODEL.md)
- Current phase: RAW-1 — Core Data Model
- Implemented: Pydantic domain models and SQLite persistence
- Verification: automated tests are committed; execution is still pending

## Requirements

- Python 3.12+
- Pydantic 2.x

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

## Minimal usage

```python
from raw.models import Project, Source, Claim, RelationRef
from raw.store import SQLiteStore

with SQLiteStore("raw.sqlite3") as store:
    project = store.save(Project(name="FGSA Literature Mapping"))
    source = store.save(Source(title="Example publication"))
    claim = store.save(Claim(
        statement="An explicitly marked hypothesis",
        claim_type="hypothesis",
        relations=[RelationRef(target_id=source.id, type="derived_from")],
    ))

    restored = store.get(claim.id)
    print(restored.statement)
```

RAW-1 is limited to domain models, validation, identifiers, typed relations, SQLite persistence, and integrity tests. Discovery, PDF extraction, UI, LLM integrations, and architecture generation belong to later phases in PROJECT_SPEC.md.
