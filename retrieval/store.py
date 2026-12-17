"""ChromaDB vector store for the knowledge base (local embeddings, no API cost)."""
from functools import lru_cache
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

BASE_DIR = Path(__file__).resolve().parent.parent
STORE_DIR = BASE_DIR / "data" / "vector_store"
COLLECTION = "clauses"

@lru_cache
def _collection():
    client = chromadb.PersistentClient(path=str(STORE_DIR))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    return client.get_or_create_collection(COLLECTION, embedding_function=ef)

def add_clauses(clauses: list[dict]) -> None:
    col = _collection()
    col.upsert(
        ids=[c["id"] for c in clauses],
        documents=[c["text"] for c in clauses],
        metadatas=[
            {"source": c.get("source", ""), "eff_from": c.get("eff_from", ""), "eff_to": c.get("eff_to", "")}
            for c in clauses
        ],
    )

def search(query: str, n_results: int = 4, as_of: str | None = None) -> list[dict]:
    """Return the most relevant clauses, keeping only those in force on `as_of` (YYYY-MM-DD)."""
    col = _collection()
    res = col.query(query_texts=[query], n_results=n_results * 4 if as_of else n_results)
    docs = res["documents"][0] if res.get("documents") else []
    metas = res["metadatas"][0] if res.get("metadatas") else []
    ids = res["ids"][0] if res.get("ids") else []
    hits: list[dict] = []
    for i, doc in enumerate(docs):
        meta = metas[i] or {}
        if as_of and not _effective(meta, as_of):
            continue
        hits.append({"id": ids[i], "text": doc, "source": meta.get("source", ""),
                     "eff_from": meta.get("eff_from", ""), "eff_to": meta.get("eff_to", "")})
        if len(hits) >= n_results:
            break
    return hits

def _effective(meta: dict, as_of: str) -> bool:
    ef, et = meta.get("eff_from") or "", meta.get("eff_to") or ""
    if ef and as_of < ef:
        return False
    if et and as_of > et:
        return False
    return True
