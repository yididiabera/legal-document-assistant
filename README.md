# Legal Document Assistant

A citation-aware agentic RAG assistant for grounded question answering over legal documents. The backend ingests a local document, chunks it with page metadata, stores embeddings in ChromaDB, retrieves relevant passages, critiques retrieval quality, generates a grounded answer with OpenAI, then critiques and refines that answer before returning it over WebSocket to the frontend.

## Current document

The repository is currently set up to ingest the PDF placed at the project root:

- `Commercial-Code-of-Ethiopia-English-Proclamation-No.-1243_2021.pdf`

You can replace it with another PDF later, or set `LEGAL_DOCUMENT_PATH` in `backend/.env`.

## Architecture

- `backend/app/api/app.py`: FastAPI + WebSocket streaming API
- `backend/app/core/orchestrator/legal_rag.py`: retrieval, critique, generation, refinement, and fallback orchestration
- `backend/app/rag/ingestion/pdf_loader.py`: page-level text extraction with `pypdf` and an optional OCR fallback
- `backend/app/rag/chunking/legal_chunker.py`: legal-text chunking with citation-aware metadata
- `backend/app/adapters/vector_store/chroma_store.py`: ChromaDB storage and retrieval
- `backend/app/adapters/llm/openai_adapter.py`: OpenAI Responses API integration
- `backend/app/adapters/embeddings/huggingface_adapter.py`: sentence-transformer embeddings
- `backend/app/main.py`: compatibility entrypoint exporting the FastAPI app
- `frontend/`: Next.js chat interface for sending questions and showing live status updates

## Setup

### Backend

```powershell
cd backend
py -3.11 -m venv venv311
venv311\Scripts\python -m pip install --upgrade pip
venv311\Scripts\python -m pip install -r requirements.txt
```

Create `backend/.env`:

```env
OPENAI_API_KEY=your_key_here
PORT=8001
FRONTEND_URL=http://localhost:3000
CHROMA_PERSIST_DIRECTORY=./chroma_db
LEGAL_DOCUMENT_PATH=../Commercial-Code-of-Ethiopia-English-Proclamation-No.-1243_2021.pdf
DOCUMENT_COLLECTION_NAME=legal_docs
```

Ingest the PDF:

```powershell
venv311\Scripts\python -m app.services.ingester --rebuild
```

For scanned English PDFs, install Poppler (`pdftoppm`) and Tesseract with English language data (`eng`). Put both executables on `PATH` before running ingestion. The loader uses OCR on pages where `pypdf` finds no embedded text and keeps the original page numbers for citations. If OCR yields no text on a page, ingestion skips that page and logs its number. OCR accuracy depends on scan quality.

Run the API:

```powershell
venv311\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Set `frontend/.env.local` if needed:

```env
NEXT_PUBLIC_WEBSOCKET_URL=ws://localhost:8001/ws
```

## Testing

- Backend health: `http://localhost:8001/health`
- WebSocket smoke test: `backend/test_websocket.py`
- Full local system test: `test_system.py`
- CI-safe backend smoke tests: `cd backend && python -m pytest tests`
- CI-safe frontend checks: `cd frontend && npm run type-check && npm run build`

## CI

The repository now includes a minimal GitHub Actions workflow at `.github/workflows/ci.yml`.

It intentionally runs only checks that are safe on a fresh runner:

- backend dependency install on Python `3.11`
- backend smoke tests that do not require a live server or `OPENAI_API_KEY`
- frontend install, type-check, and production build on Node `20`

The local end-to-end scripts remain manual checks because they expect running backend and frontend services.

## Notes

- The assistant is grounded in the ingested document only.
- Answers should be treated as document navigation help, not legal advice.
- `backend/.env` and `backend/chroma_db/` are local artifacts and should not be committed.
