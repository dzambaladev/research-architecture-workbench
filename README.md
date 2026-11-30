# Research Architecture Workbench (RAW)

RAW is a local research workbench for designing, formalizing, comparing, and experimentally testing architectures that combine generative systems with formal mechanisms.

## Current implementation status

- Project specification: [PROJECT_SPEC.md](PROJECT_SPEC.md)
- Core data model: [DATA_MODEL.md](DATA_MODEL.md)
- RAW-2 execution design: [RAW2_DESIGN.md](RAW2_DESIGN.md)
- Current phase: RAW-2 — Evidence Engine
- Status: **design committed; implementation pending**
- Verification: **26 tests passed** on Python 3.12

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

RAW-1 delivers domain models, validation, identifiers, typed relations, SQLite persistence, and integrity tests. Discovery, PDF extraction, UI, LLM integrations, and architecture generation belong to later phases in PROJECT_SPEC.md.

## Verification

[GitHub Actions — RAW tests](https://github.com/dzambaladev/research-architecture-workbench/actions/runs/46329777108)
