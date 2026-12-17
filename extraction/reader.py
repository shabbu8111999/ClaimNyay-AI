"""Read text from PDFs (local pypdf, no API calls)."""
from pathlib import Path
from typing import BinaryIO
from pypdf import PdfReader

def read_pdf_text(source: str | Path | BinaryIO) -> str:
    """Return all text from a PDF, pages joined in order.

    `source` can be a file path or an open binary file (an upload).
    Runs offline, so it costs nothing.
    """
    reader = PdfReader(source)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages).strip()

def read_pdf_pages(source: str | Path | BinaryIO) -> list[str]:
    """Return each page's text separately."""
    reader = PdfReader(source)
    return [(page.extract_text() or "").strip() for page in reader.pages]