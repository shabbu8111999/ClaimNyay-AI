"""Citation verifier: keep a quote only if it appears near-verbatim in a source clause."""
import re

def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()

def is_verbatim(quote: str, sources: list[str]) -> bool:
    q = _normalize(quote)
    return bool(q) and any(q in _normalize(src) for src in sources)

def verify_verdict(verdict: dict, sources: list[str]) -> dict:
    """Mark the citation verified; if it can't be verified, downgrade to need_more_info."""
    citation = (verdict.get("citation") or "").strip()
    verified = is_verbatim(citation, sources)
    out = dict(verdict)
    out["citation_verified"] = verified
    if not verified and out.get("verdict") in {"valid", "contestable"}:
        out["verdict"] = "need_more_info"
        out["note"] = "Citation could not be verified against the source clauses."
    return out
