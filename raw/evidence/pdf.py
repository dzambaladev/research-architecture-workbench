"""Safe local PDF registration and page-level text extraction."""
from __future__ import annotations
import hashlib
import shutil
from pathlib import Path

DEFAULT_MAX_BYTES = 50 * 1024 * 1024

class PDFError(ValueError):
    pass

def register_pdf(path: str | Path, managed_dir: str | Path, max_bytes: int = DEFAULT_MAX_BYTES) -> dict:
    source = Path(path).expanduser()
    if not source.is_file():
        raise PDFError("PDF file does not exist or is not a regular file")
    size = source.stat().st_size
    if size <= 0 or size > max_bytes:
        raise PDFError(f"PDF size must be between 1 and {max_bytes} bytes")
    raw = source.read_bytes()
    if not raw.startswith(b"%PDF-"):
        raise PDFError("file does not have a PDF signature")
    try:
        import fitz
        document = fitz.open(stream=raw, filetype="pdf")
        if document.is_encrypted and document.needs_pass:
            raise PDFError("encrypted PDF requires a password")
        page_count = len(document)
        document.close()
    except PDFError:
        raise
    except Exception as exc:
        raise PDFError(f"invalid or unreadable PDF: {exc}") from exc
    checksum = hashlib.sha256(raw).hexdigest()
    root = Path(managed_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    destination = (root / f"{checksum}.pdf").resolve()
    if destination.parent != root:
        raise PDFError("unsafe managed PDF destination")
    if not destination.exists():
        shutil.copyfile(source, destination)
    return {"path": destination, "relative_path": destination.name,
            "checksum": checksum, "page_count": page_count, "size": size}

def extract_pdf_pages(path: str | Path) -> list[dict]:
    try:
        import fitz
        document = fitz.open(path)
    except Exception as exc:
        raise PDFError(f"cannot open managed PDF: {exc}") from exc
    pages = []
    try:
        for index, page in enumerate(document):
            text = page.get_text("text").strip()
            pages.append({"page": index + 1, "text": text, "has_text": bool(text)})
    finally:
        document.close()
    return pages
