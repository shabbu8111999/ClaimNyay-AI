"""Build the knowledge base: load clauses from JSONL into the vector store (no API cost)."""
import json
from pathlib import Path

from retrieval.store import add_clauses

BASE_DIR = Path(__file__).resolve().parent.parent
CLAUSES_FILE = BASE_DIR / "data" / "knowledge_base" / "clauses.jsonl"

def load_clauses(path: Path = CLAUSES_FILE) -> list[dict]:
    clauses = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                clauses.append(json.loads(line))
    return clauses

def main() -> None:
    clauses = load_clauses()
    add_clauses(clauses)
    print(f"Ingested {len(clauses)} clauses into the vector store.")

if __name__ == "__main__":
    main()
