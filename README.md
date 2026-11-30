# Research Architecture Workbench (RAW)

RAW is a local research workbench for designing, formalizing, comparing, and experimentally testing architectures that combine generative systems with formal mechanisms.

## Current implementation status

- Project specification: [PROJECT_SPEC.md](PROJECT_SPEC.md)
- Core data model: [DATA_MODEL.md](DATA_MODEL.md)
- RAW-2 execution design: [RAW2_DESIGN.md](RAW2_DESIGN.md)
- Current phase: RAW-2 — Evidence Engine
- Status: **RAW-2 implementation in progress; verification pending**
- Previous stable verification: **46 tests passed** on Python 3.12

## Requirements

- Python 3.12+
- Pydantic 2.x
- bibtexparser 1.4.x
- PyMuPDF 1.x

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

## Evidence Engine usage

```python
from raw.evidence import EvidenceService
from raw.models import Project
from raw.store import SQLiteStore

with SQLiteStore("raw.sqlite3") as store:
    project = store.save(Project(name="FGSA Literature Mapping"))
    evidence = EvidenceService(store)

    # DOI lookup uses Crossref first and OpenAlex as fallback.
    imported = evidence.import_doi("10.1234/example")
    if imported.source_id:
        source_id = imported.source_id

        # Attach a user-provided local PDF; no remote PDF crawler is used.
        evidence.attach_pdf(source_id, "./papers/example.pdf")
        pages = evidence.extract_pages(source_id)

        # Create Evidence only from a reviewed excerpt.
        excerpt = evidence.create_evidence(
            source_id,
            pages[0]["text"],
            locator="page:1",
            extraction_method="pymupdf",
        )

        # Evidence does not automatically mark a Claim as supported.
        claim = evidence.create_claim(
            "A descriptive statement from the paper",
            claim_type="descriptive",
            evidence_ids=[excerpt.id],
            epistemic_status="unverified",
        )

    # BibTeX and CSV imports are also available without network access.
    # outcomes, issues = evidence.import_bibtex("./library.bib")
    # outcomes, issues = evidence.import_csv("./library.csv")

    json_export = evidence.export_json()
    markdown_register = evidence.export_markdown()
```

Provider search is available through `search_publications` and `import_search_results`. When a `project_id` is supplied, query, provider, limit, timestamp, and compact result identifiers are stored in the Project's evidence-search history.

Local PDFs are copied into `.raw/data/pdfs/` by default. This directory, local databases, and secrets are excluded by `.gitignore`.

RAW-1 supplies the validated domain models and SQLite persistence. RAW-2 adds source discovery/import, conservative deduplication, local PDF extraction, Evidence/Claim services, provenance, and corpus export. UI, LLM integrations, architecture generation, and operator execution remain later phases.

## Verification

[GitHub Actions — RAW tests](https://github.com/dzambaladev/research-architecture-workbench/actions/runs/46329777108)
