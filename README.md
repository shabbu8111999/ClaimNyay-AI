# ClaimNyay

An AI agent that helps people in India check rejected or partly paid health insurance claims.

> **Status:** working prototype. Uploading the documents, getting a verdict for each deduction with a verified citation, and drafting a grievance all work end-to-end. Not legal advice.

## Problem Statement

- **Claims are often rejected.** In a LocalCircles survey of about 54,000 people, 4 in 10 policyholders said their claim was fully or partly rejected without a valid reason (Times of India).
- **Health insurance gets the most complaints.** Of 66,758 complaints received by Insurance Samadhan, 64.5% were about health insurance (The Economic Times, Nov 2026).
- **The insurer's decision is hard to check.** Rejection letters give short, technical reasons. The answer is buried in long policy documents and the rules of IRDAI (India's insurance regulator).
- **The rules change over time.** In 2024, IRDAI cut the maximum pre-existing-disease waiting period to 36 months and the moratorium period from 96 to 60 months (Business Today). So the right rule depends on the claim date.
- **Complaining is hard.** Each step has its own rules and deadlines, and expert help costs money.

## What it does

- You upload three PDFs: the rejection/settlement letter, the policy, and the hospital bill.
- For each deduction it gives a verdict — **Valid**, **Contestable**, or **Need more info** — and quotes the exact clause behind it.
- Every quote is checked word-for-word against the source document. If it doesn't match, it is dropped.
- It applies the rule that was in force on the claim date (the 2024 rules for a recent claim, older rules for an older claim).
- For contestable deductions, it drafts a grievance (complaint) letter.

## How it works

1. Read the PDFs and pull out each deduction and its reason (pypdf + Claude, validated with Pydantic).
2. Mask Aadhaar / PAN / phone before anything is sent to the model (Presidio).
3. For each deduction, search the IRDAI knowledge base for the clause in force on the claim date (ChromaDB vector search + a date filter).
4. Ask Claude for a verdict and a word-for-word citation, then verify that citation against the retrieved clause.
5. Draft a grievance letter for the contestable items.

The cost of every run (tokens and USD) is printed to the terminal and shown in the UI.

## Run it locally

```bash
uv sync
uv run python -m spacy download en_core_web_lg      # model that Presidio needs

# add your key to .env:
#   ANTHROPIC_API_KEY=sk-...
#   CLAUDE_MODEL=claude-haiku-5-5        # cheap model, good for testing

# put the IRDAI PDFs in data/knowledge_base/ (see below), then build the KB:
uv run --no-sync python -m knowledge.ingest

# start the server:
uv run --no-sync uvicorn app:app --reload
```

Open `http://127.0.0.1:8000`, upload the three PDFs (ready-made samples are in `data/samples/`), and click **Analyse**. Use `--no-sync` so the spaCy model isn't removed.

## Knowledge base (real IRDAI text)

The clauses come from real public IRDAI documents, not hand-written summaries:
- IRDAI Master Circular on Health Insurance Business (2024)
- IRDAI list of non-payable items

These PDFs are not kept in the repo; the exact sources are listed in `knowledge/ingest.py`. Download them into `data/knowledge_base/` and run the ingest step. Retrieval and the citation check are both grounded in this real text.

## Tech stack

- **Backend:** FastAPI + Uvicorn, serving a plain HTML/CSS/JS frontend
- **LLM:** Claude via the `anthropic` SDK (model chosen in `.env`)
- **Agent:** LangGraph — extract → retrieve → verdict → verify → grievance
- **RAG:** ChromaDB vector store + sentence-transformers embeddings, with date-aware clause filtering
- **Documents:** pypdf for text, Pydantic for validation
- **Safety:** Presidio masks Aadhaar / PAN / phone
- **Cost:** per-call token and cost tracking

## Project structure

```
app.py          FastAPI app (API + serves the frontend)
config/         settings, Claude client, cost tracking
extraction/     read PDFs + Pydantic schemas + turn text into structured fields
knowledge/      ingest the real IRDAI PDFs into the knowledge base
retrieval/      ChromaDB vector store + date-aware clause search
agent/          LangGraph pipeline + verbatim citation check
guardrails/     Aadhaar / PAN / phone masking
frontend/       claim.html, design.css, logic.js
data/           knowledge_base/ (sources), samples/ (demo PDFs), vector_store/ (built, ignored)
```

**Planned next:** hybrid retrieval (BM25 + reranker), MCP tools, and an evaluation harness scored on real Insurance Ombudsman / court decisions.
