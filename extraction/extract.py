"""Turn raw document text into a structured ClaimCase using Claude (spends credits when called)."""
import json

from config.llm import complete
from extraction.schemas import ClaimCase

_SYSTEM = (
    "You extract structured data from Indian health-insurance documents. "
    "Return ONLY valid JSON, no explanation. Use null for anything not stated. "
    "Dates as YYYY-MM-DD. Amounts as plain numbers (no symbol, no commas). "
    "status must be one of: rejected, partially_paid, paid, unknown. "
    "Every bill line item must include a numeric amount (use 0 if unknown)."
)

_TEMPLATE = """Extract this JSON shape (fill from the documents, null if unknown):
{schema}

--- REJECTION / SETTLEMENT LETTER ---
{letter}

--- POLICY ---
{policy}

--- HOSPITAL BILL ---
{bill}
"""

def _schema_hint() -> str:
    return json.dumps({
        "policy": {"insurer": None, "plan_name": None, "policy_number": None,
                   "policy_start_date": None, "sum_insured": None},
        "bill": {"hospital_name": None, "admission_date": None, "discharge_date": None,
                 "line_items": [{"description": "room rent", "amount": 0}], "total_amount": None},
        "rejection": {"claim_number": None, "decision_date": None, "status": "partially_paid",
                      "total_claimed": None, "total_approved": None,
                      "deductions": [{"description": "", "amount": None, "reason": None, "clause_cited": None}]},
    }, indent=2)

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

def extract_case(letter: str, policy: str, bill: str) -> ClaimCase:
    prompt = _TEMPLATE.format(schema=_schema_hint(), letter=letter, policy=policy, bill=bill)
    raw = complete(system=_SYSTEM, user=prompt, max_tokens=1500)
    return ClaimCase.model_validate(_parse_json(raw))
