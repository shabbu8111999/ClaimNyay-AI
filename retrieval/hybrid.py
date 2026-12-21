"""Hybrid retrieval: combine vector similarity with BM25 keyword scores."""
import re

from rank_bm25 import BM25Okapi

from retrieval.store import _collection, _effective


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _norm(xs: list[float]) -> list[float]:
    lo, hi = min(xs), max(xs)
    return [(x - lo) / (hi - lo) if hi > lo else 0.0 for x in xs]


def hybrid_search(query: str, n_results: int = 4, as_of: str | None = None) -> list[dict]:
    """Rank clauses by 0.5*vector + 0.5*BM25, then keep those in force on `as_of`."""
    col = _collection()
    data = col.get()
    ids, docs = data["ids"], data["documents"]
    metas = data["metadatas"] or [{} for _ in ids]
    if not docs:
        return []

    kw = list(BM25Okapi([_tokenize(d) for d in docs]).get_scores(_tokenize(query)))

    vres = col.query(query_texts=[query], n_results=len(docs))
    dist_by_id = dict(zip(vres["ids"][0], vres["distances"][0]))
    maxd = max(vres["distances"][0]) or 1.0
    vec = [1.0 - dist_by_id.get(i, maxd) / maxd for i in ids]

    kw_n, vec_n = _norm(kw), _norm(vec)
    ranked = sorted(
        ((0.5 * vec_n[j] + 0.5 * kw_n[j], ids[j], docs[j], metas[j] or {}) for j in range(len(ids))),
        key=lambda t: t[0],
        reverse=True,
    )

    hits = []
    for _, i, doc, meta in ranked:
        if as_of and not _effective(meta, as_of):
            continue
        hits.append({"id": i, "text": doc, "source": meta.get("source", ""),
                     "eff_from": meta.get("eff_from", ""), "eff_to": meta.get("eff_to", "")})
        if len(hits) >= n_results:
            break
    return hits
