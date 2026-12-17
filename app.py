"""FastAPI entry point: serves the JSON API and the frontend."""
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config.settings import get_settings
from guardrails.pii import redact
from extraction.reader import read_pdf_text
from extraction.extract import extract_case
from agent.graph import run_analysis

from config.cost import totals

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

settings = get_settings()
app = FastAPI(title="ClaimNyay")

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "model": settings.claude_model}

@app.get("/api/cost")
def cost() -> dict:
    """Running token + cost totals for this server session."""
    return totals()

@app.post("/api/analyze")
async def analyze(
    letter: UploadFile = File(...),
    policy: UploadFile = File(...),
    bill: UploadFile = File(...),
) -> dict:
    """Read the three PDFs, extract the case, return a verdict per deduction. Spends credits."""
    before = totals()["cost_usd"]

    letter_text = redact(read_pdf_text(letter.file))
    policy_text = redact(read_pdf_text(policy.file))
    bill_text = redact(read_pdf_text(bill.file))

    case = extract_case(letter_text, policy_text, bill_text)
    case_dict = case.model_dump(mode="json")

    claim_date = case.bill.admission_date or case.rejection.decision_date
    as_of = claim_date.isoformat() if claim_date else None

    result = run_analysis(case_dict, as_of)
    after = totals()["cost_usd"]

    return {
        "case": case_dict,
        "cost_usd_this_request": round(after - before, 6),
        "session_cost_usd": round(after, 6),
        **result,
    }

@app.get("/")
def home() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "claim.html")
