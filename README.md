# ClaimNyay

An AI agent that helps people in India check rejected or partly paid health insurance claims.

## Problem Statement

- **Claims are often rejected.** In a LocalCircles survey of about 54,000 people, 4 in 10 policyholders said their claim was fully or partly rejected without a valid reason (Times of India).
- **Health insurance gets the most complaints.** Of 66,758 complaints received by Insurance Samadhan, 64.5% were about health insurance (The Economic Times, Nov 2026).
- **The insurer's decision is hard to check.** Rejection letters give short, technical reasons. The answer is buried in long policy documents and the rules of IRDAI (India's insurance regulator).
- **The rules change over time.** In 2024, IRDAI cut the maximum waiting period for pre-existing diseases to 36 months, and the moratorium period from 96 to 60 months (Business Today). So the right rule depends on the claim date.
- **Complaining is hard.** Each complaint step has its own rules and deadlines, and expert help costs money.

## How ClaimNyay helps

- Upload your rejection letter, policy document and hospital bill. ClaimNyay checks every deduction and marks it **Valid**, **Contestable** or **Need more info**.
- It shows the exact policy clause or IRDAI rule behind each verdict. Every quote is checked word-for-word against the source.
- It uses the rule that applied on your claim date.
- It explains the result in simple English or Hindi.
- It drafts a grievance (complaint) letter for you.
- It shows where to complain next, and by when: insurer → Bima Bharosa → Insurance Ombudsman.

## Tech Stack

| Area | Tool | Role in ClaimNyay |
|---|---|---|
| Backend / API | FastAPI | Serves the app and accepts the uploaded documents |
| | Uvicorn | Runs the FastAPI server |
| | python-multipart | Handles PDF file uploads |
| | Pydantic | Validates data and defines the extraction schemas |
| | pydantic-settings | Loads the API key and config from `.env` |
| LLM + Agent | anthropic | Calls Claude |
| | LangGraph | Runs the agent: retrieve → verify citation → human review |
| Document AI | pypdf | Reads text from the policy and bill PDFs |
| Retrieval (hybrid RAG) | ChromaDB | Local vector store for the knowledge base |
| | sentence-transformers | Embeddings and the reranker |
| | rank-bm25 | Keyword search (the BM25 half of hybrid search) |
| MCP server | mcp | Exposes the tools (`lookup_clause`, `check_non_payable_item`, `compute_waiting_period`, `draft_grievance`) |
| Guardrails / PII | Presidio | Detects and masks Aadhaar / PAN |
| | spaCy | NLP model that Presidio runs on |
| Observability + evals | Langfuse | Traces each run and tracks cost per case |
| | scikit-learn | Accuracy, macro-F1 and Cohen's κ |
| | pandas | Holds the evaluation dataset |
| Reliability | tenacity | Retries Claude calls on rate limits and timeouts |
| Dev | pytest, ruff | Tests with the eval gate, plus lint and format |

## Project Structure

```
ClaimNyay-AI/
├── app.py                  # FastAPI entry point: serves the API + frontend
├── config/
│   └── settings.py         # loads API keys and settings from .env
├── extraction/             # read the uploaded documents
│   ├── schemas.py          # Pydantic models for the extracted fields
│   └── reader.py           # parse PDFs, then validate and repair
├── knowledge/
│   └── ingest.py           # build the knowledge base (clauses + effective dates)
├── retrieval/              # find the right clause
│   ├── store.py            # ChromaDB vector store
│   └── hybrid.py           # BM25 + vector + reranker
├── agent/                  # the reasoning agent
│   ├── graph.py            # LangGraph wiring
│   ├── nodes.py            # the steps (retrieve, verdict, review)
│   └── verifier.py         # verbatim citation check
├── mcp_server/
│   ├── server.py           # MCP server
│   └── tools.py            # lookup_clause, check_non_payable_item, compute_waiting_period, draft_grievance
├── guardrails/             # safety layer
│   ├── pii.py              # Aadhaar / PAN masking (Presidio)
│   └── safety.py           # injection defence, refusal, disclaimer
├── evals/                  # measure quality on real decided cases
│   ├── dataset.py          # load the gold set
│   ├── metrics.py          # accuracy, macro-F1, Cohen's kappa
│   └── run_eval.py         # run the eval + report (CI gate)
├── frontend/               # plain HTML / CSS / JS UI
│   ├── claim.html          # the page
│   ├── design.css          # styling
│   └── logic.js            # calls the API, renders the verdicts
├── data/
│   ├── knowledge_base/     # IRDAI circular, non-payable list, policy PDFs
│   ├── eval/               # labelled real Ombudsman / court cases
│   └── samples/            # synthetic documents for the demo
├── tests/                  # pytest: unit tests + eval-gate inputs
├── requirements.txt
├── pyproject.toml
└── .env.example            # template for the keys that go in .env
```

> Work in progress. Not legal advice.
