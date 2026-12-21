"""The agent's reasoning steps (each LLM call spends credits)."""
import json
from datetime import date

from config.llm import complete
from retrieval.hybrid import hybrid_search

_VERDICT_SYSTEM = (
    "You help an Indian health-insurance policyholder judge a claim deduction. "
    "Base your judgement on the clauses provided and the policy facts given (dates and "
    "elapsed months); do not invent other rules. If a clause depends on how long the policy "
    "has been active (waiting period, moratorium), use the elapsed months stated. "
    "Moratorium and waiting-period rules apply only to non-disclosure or pre-existing-disease "
    "disputes; they do not make a non-payable-item exclusion contestable. "
    "Choose verdict: 'valid' (deduction is correct), 'contestable' (worth challenging), "
    "or 'need_more_info'. Quote the single most relevant clause VERBATIM as the citation. "
    'Return ONLY JSON: {"verdict": "...", "reason": "...", "citation": "exact text from a clause"}'
)

_GRIEVANCE_SYSTEM = (
    "Draft a short, polite grievance letter in simple English for an Indian "
    "health-insurance policyholder. Use only the facts and clauses given; invent nothing."
)


def _months_between(start_iso: str | None, end_iso: str | None) -> int | None:
    """Whole months between two YYYY-MM-DD dates, or None if either is missing/invalid."""
    if not start_iso or not end_iso:
        return None
    try:
        s, e = date.fromisoformat(start_iso), date.fromisoformat(end_iso)
    except ValueError:
        return None
    return (e.year - s.year) * 12 + (e.month - s.month)


def build_policy_context(case: dict, as_of: str | None) -> str:
    """One line of policy facts the verdict step can reason over (dates + elapsed months)."""
    start = case.get("policy", {}).get("policy_start_date")
    months = _months_between(start, as_of)
    parts = []
    if start:
        parts.append(f"Policy start date: {start}.")
    if as_of:
        parts.append(f"Claim date: {as_of}.")
    if months is not None:
        parts.append(f"The policy has been continuously active for about {months} months on the claim date.")
    return " ".join(parts) or "Policy dates not available."


def analyze_deduction(deduction: dict, as_of: str | None, policy_context: str = "") -> dict:
    query = f"{deduction.get('description', '')} {deduction.get('reason', '')}".strip()
    clauses = hybrid_search(query, n_results=4, as_of=as_of)
    clause_text = "\n\n".join(f"[{c['source']}] {c['text']}" for c in clauses) or "No clauses found."
    user = (
        f"Policy facts: {policy_context}\n\n"
        f"Deduction:\n{json.dumps(deduction)}\n\n"
        f"Clauses in force on the claim date:\n{clause_text}"
    )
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
