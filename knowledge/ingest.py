"""Build the knowledge base from real source PDFs (+ optional curated clauses.jsonl)."""
import json
import re
from pathlib import Path

from extraction.reader import read_pdf_text
from retrieval.store import add_clauses

BASE_DIR = Path(__file__).resolve().parent.parent
KB_DIR = BASE_DIR / "data" / "knowledge_base"
CLAUSES_FILE = KB_DIR / "clauses.jsonl"

# Real source documents, each tagged with the period it was in force.
SOURCES = [
    {
        "file": "irdai_master_circular_health_2024.pdf",
        "source": "IRDAI Master Circular on Health Insurance Business, 29 May 2024",
        "eff_from": "2024-04-01",
        "eff_to": "",
    },
    {
        "file": "irdai_non_payable_items.pdf",
        "source": "IRDAI List of Non-Payable (Non-Medical) Items",
        "eff_from": "2020-10-01",
        "eff_to": "",
    },
]


def chunk_text(text: str, size: int = 1000, overlap: int = 150) -> list[str]:
    """Split text into overlapping chunks, preferring sentence/line breaks."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    chunks, start, n = [], 0, len(text)
    while start < n:
        end = min(start + size, n)
        if end < n:
            brk = text.rfind(". ", start + size // 2, end)
            if brk == -1:
                brk = text.rfind("\n", start + size // 2, end)
            if brk != -1:
                end = brk + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = end - overlap
    return chunks


def ingest_pdf(file: str, source: str, eff_from: str, eff_to: str) -> int:
    path = KB_DIR / file
    chunks = chunk_text(read_pdf_text(path))
    clauses = [
        {"id": f"{path.stem}-{i:03d}", "text": c, "source": source, "eff_from": eff_from, "eff_to": eff_to}
        for i, c in enumerate(chunks)
    ]
    add_clauses(clauses)
    return len(clauses)


def load_clauses(path: Path = CLAUSES_FILE) -> list[dict]:
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def main() -> None:
    total = 0
    for s in SOURCES:
        if (KB_DIR / s["file"]).exists():
            n = ingest_pdf(s["file"], s["source"], s["eff_from"], s["eff_to"])
            print(f"Ingested {n} chunks from {s['file']}")
            total += n
        else:
            print(f"Skipped missing {s['file']}")
    curated = load_clauses()
    if curated:
        add_clauses(curated)
        print(f"Ingested {len(curated)} curated clauses from clauses.jsonl")
        total += len(curated)
    print(f"Knowledge base now holds ~{total} entries.")


if __name__ == "__main__":
    main()
