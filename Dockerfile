# ClaimNyay on Hugging Face Spaces (Docker SDK). Serves on port 7860.
FROM python:3.11-slim

# OpenMP runtime needed by scikit-learn / torch
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# uv for fast, reproducible installs from uv.lock
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# HF Spaces runs the container as UID 1000; make /app writable by that user
RUN useradd -m -u 1000 user && mkdir -p /app && chown -R user:user /app
USER user

ENV HOME=/home/user \
    PATH="/app/.venv/bin:/home/user/.local/bin:$PATH" \
    HF_HOME=/home/user/.cache/huggingface \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY --chown=user . /app

# Install locked runtime dependencies (no dev group)
RUN uv sync --frozen --no-dev

# Download the spaCy model Presidio needs, then build the vector store from the
# IRDAI PDFs. --no-sync stops uv from pruning the spaCy model it just installed.
RUN uv run --no-sync python -m spacy download en_core_web_lg \
    && uv run --no-sync python -m knowledge.ingest

EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860", "--app-dir", "/app"]
