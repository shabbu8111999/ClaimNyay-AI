"""The agent steps used by the graph."""
"""The agent's reasoning steps (each LLM call spends credits)."""
import json

from config.llm import complete
from retrieval.store import search

_VERDICT_SYSTEM = (
    "You help an Indian health-insurance policyholder judge a claim deduction. "
    "Use ONLY the clauses provided; do not rely on outside knowledge. "
    "Choose verdict: 'valid' (deduction is correct), 'contestable' (worth challenging), "
    "or 'need_more_info'. Quote the single most relevant clause VERBATIM as the citation. "
    'Return ONLY JSON: {"verdict": "...", "reason": "...", "citation": "exact text from a clause"}'
)

_GRIEVANCE_SYSTEM = (
    "Draft a short, polite grievance letter in simple English for an Indian "
    "health-insurance policyholder. Use only the facts and clauses given; invent nothing."
)

def analyze_deduction(deduction: dict, as_of: str | None) -> dict:
    query = f"{deduction.get('description', '')} {deduction.get('reason', '')}".strip()
    clauses = search(query, n_results=4, as_of=as_of)
    clause_text = "\n\n".join(f"[{c['source']}] {c['text']}" for c in clauses) or "No clauses found."
    user = f"Deduction:\n{json.dumps(deduction)}\n\nClauses in force on the claim date:\n{clause_text}"
    data = _parse_json(complete(system=_VERDICT_SYSTEM, user=user, max_tokens=500))
    data["deduction"] = deduction.get("description", "")
    data["_sources"] = [c["text"] for c in clauses]
    return data

def draft_grievance(case: dict, verdicts: list[dict]) -> str:
    contestable = [v for v in verdicts if v.get("verdict") == "contestable"]
    if not contestable:
        return ""
    user = (
        f"Policy: {json.dumps(case.get('policy', {}))}\n"
        f"Claim number: {case.get('rejection', {}).get('claim_number')}\n\n"
        f"Contestable deductions:\n{json.dumps(contestable, indent=2, default=str)}"
    )
    return complete(system=_GRIEVANCE_SYSTEM, user=user, max_tokens=800)

def _parse_json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end != -1:
            return json.loads(raw[start:end + 1])
        raise
