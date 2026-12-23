---
title: ClaimNyay
emoji: ⚖️
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.34.0
app_file: gradio_app.py
pinned: false
---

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
3. For each deduction, search the IRDAI knowledge base for the clause in force on the claim date (hybrid BM25 + vector search with a date filter).
4. Ask Claude for a verdict and a word-for-word citation, then verify that citation against the retrieved clause.
5. Draft a grievance letter for the contestable items.

The cost of every run (tokens and USD) is tracked per call.

## Run it locally

```bash
uv sync
uv run python -m spacy download en_core_web_lg      # model that Presidio needs

# add your key to .env:
#   ANTHROPIC_API_KEY=sk-...
#   CLAUDE_MODEL=claude-haiku-5-5        # optional; cheap model, good for testing

uv run --no-sync python -m knowledge.ingest          # build the vector store from the IRDAI PDFs
uv run --no-sync python gradio_app.py                # Gradio UI  (or: uvicorn app:app --reload)
```

Open the local URL Gradio prints, upload the three PDFs (samples are in `data/samples/`), and click **Analyse**.

## Knowledge base (real IRDAI text)

The clauses come from real public IRDAI documents, included in `data/knowledge_base/`:
- IRDAI Master Circular on Health Insurance Business (2024)
- IRDAI list of non-payable items

`knowledge/ingest.py` parses them into a ChromaDB store, so retrieval and the citation check are grounded in real regulatory text.

## Deploy (free, Hugging Face Spaces)

The hosted demo runs as a Gradio app (`gradio_app.py`) that reuses the same backend. On a free Hugging Face account:

1. Create a new **Space** → SDK **Gradio** → hardware **ZeroGPU** (the free option for personal accounts; CPU and Docker Spaces now need a paid plan).
2. Push this repo to the Space.
3. Add `ANTHROPIC_API_KEY` as a **Secret** and `CLAUDE_MODEL=claude-haiku-5-5` as a **Variable**.

The Space installs the dependencies, downloads the spaCy model, and builds the vector store on first start.

## Tech stack

- **UI:** Gradio for the hosted demo (`gradio_app.py`); FastAPI + HTML/CSS/JS for local (`app.py`)
- **LLM:** Claude via the `anthropic` SDK (model chosen by the `CLAUDE_MODEL` env var)
- **Agent:** LangGraph — retrieve → verdict → verify → grievance
- **RAG:** ChromaDB + sentence-transformers embeddings + BM25 (hybrid search), with date-aware clause filtering
- **Documents:** pypdf for text, Pydantic for validation
- **Safety:** Presidio masks Aadhaar / PAN / phone
- **Cost:** per-call token and cost tracking

## Project structure

```
gradio_app.py   Gradio UI for the hosted demo
app.py          FastAPI app (local API + serves the HTML frontend)
config/         settings, Claude client, cost tracking
extraction/     read PDFs + Pydantic schemas + turn text into structured fields
knowledge/      ingest the real IRDAI PDFs into the knowledge base
retrieval/      ChromaDB vector store + BM25 hybrid search (date-aware)
agent/          LangGraph pipeline + verbatim citation check
guardrails/     Aadhaar / PAN / phone masking
frontend/       claim.html, design.css, logic.js
data/           knowledge_base/ (IRDAI PDFs), samples/ (demo PDFs), vector_store/ (built, ignored)
```

**Planned next:** a reranker on top of the hybrid retrieval, MCP tools, and an evaluation harness scored on real Insurance Ombudsman / court decisions.
