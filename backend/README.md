# Legal Document Assistant Backend

FastAPI backend for the Legal Document Assistant, with a persistent Chroma index and OpenAI-based answer generation.

## Standard Environment

- Python `3.11`
- Virtual environment in `backend/venv311`
- Local `.env` file for secrets

Python `3.14` is not the target for this backend. Use Python `3.11` unless you intentionally take on dependency migration work.

## Stack

- FastAPI + WebSocket streaming
- ChromaDB for local vector storage
- Hugging Face sentence-transformer embeddings
- OpenAI Responses API via the `openai` Python SDK
- `pypdf` for local PDF extraction

## Setup

```powershell
cd backend
py -3.11 -m venv venv311
venv311\Scripts\python -m pip install --upgrade pip
venv311\Scripts\python -m pip install -r requirements.txt
```

Create `backend/.env`:

```env
OPENAI_API_KEY=your_key_here
CHROMA_PERSIST_DIRECTORY=./chroma_db
FRONTEND_URL=http://localhost:3000
HOST=0.0.0.0
PORT=8001
LEGAL_DOCUMENT_PATH=../Commercial-Code-of-Ethiopia-English-Proclamation-No.-1243_2021.pdf
DOCUMENT_COLLECTION_NAME=legal_docs
```

## Ingest The PDF

```powershell
cd backend
venv311\Scripts\python -m app.services.ingester --rebuild
```

This loads the configured local PDF, extracts text page by page, chunks it, embeds it, and writes the Chroma index to `backend/chroma_db`.

## Run

```powershell
cd backend
venv311\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

Endpoints:

- `GET /`
- `GET /health`
- `WS /ws`

## Notes

- The backend expects `OPENAI_API_KEY`.
- The assistant is grounded in the ingested document only.
- The output should be treated as document navigation help, not legal advice.
- `backend/.env` and `backend/chroma_db/` are local artifacts and should not be committed.

## CI-Friendly Checks

These commands are suitable for GitHub Actions because they do not require a live server, local `.env`, or OpenAI quota:

```powershell
cd backend
python -m pytest tests
```

The existing `backend/test_websocket.py` script is still useful locally, but it is a manual smoke test because it expects the API server to already be running on `localhost:8001`.
