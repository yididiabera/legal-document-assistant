# Architecture

## Overview

This project is a legal-document Retrieval-Augmented Generation system built around a local PDF. It ingests a legal document, chunks and embeds it into ChromaDB, retrieves relevant passages for a user question, and then either:

- synthesizes a grounded answer with OpenAI, or
- falls back to a retrieval-only answer when model access is unavailable

The frontend is a Next.js chat interface that connects to the backend over WebSocket and displays streamed status updates and final answers.

The current document used by the system is:

- `Commercial-Code-of-Ethiopia-English-Proclamation-No.-1243_2021.pdf`

## High-Level System

```text
PDF
  -> ingestion
  -> chunking
  -> embeddings
  -> ChromaDB
  -> retrieval
  -> critique / generation
  -> WebSocket API
  -> frontend chat UI
```

## Backend Structure

The backend lives in `backend/app` and is organized into lightweight layers.

### API Layer

Files:

- `backend/app/main.py`
- `backend/app/api/app.py`

Responsibilities:

- FastAPI app creation
- HTTP and WebSocket endpoints
- connection management
- streaming status events to the frontend
- final answer payload formatting

`backend/app/main.py` is a thin entrypoint that exposes the FastAPI app from `backend/app/api/app.py`.

### Shared Layer

Files:

- `backend/app/shared/config.py`

Responsibilities:

- environment-driven configuration
- central settings for host, port, Chroma path, collection name, document path, model names, and thresholds

This is the single configuration source for the backend runtime.

### Core Layer

Files:

- `backend/app/core/domain/models.py`
- `backend/app/core/orchestrator/legal_rag.py`

Responsibilities:

- internal domain models:
  - raw PDF page
  - chunk record
  - retrieved chunk
- orchestration of the end-to-end legal RAG workflow

The orchestrator is the central application workflow. It coordinates:

- ingestion
- retrieval
- retrieval critique
- answer generation
- answer critique
- fallback behavior

### RAG Layer

Files:

- `backend/app/rag/ingestion/pdf_loader.py`
- `backend/app/rag/chunking/legal_chunker.py`

Responsibilities:

- loading and extracting text from the local PDF with `pypdf`
- normalizing legal text
- splitting text into chunks
- attaching metadata such as page number, section label, and chunk position

### Adapters Layer

Files:

- `backend/app/adapters/llm/openai_adapter.py`
- `backend/app/adapters/embeddings/huggingface_adapter.py`
- `backend/app/adapters/vector_store/chroma_store.py`

Responsibilities:

- isolate external dependencies from orchestration logic
- wrap OpenAI Responses API calls
- wrap Hugging Face embedding generation
- wrap ChromaDB storage and retrieval

### Compatibility Layer

Files:

- `backend/app/services/ingester.py`
- `backend/app/services/processors.py`
- `backend/app/services/storers.py`
- `backend/app/services/rag_graph.py`

Responsibilities:

- preserve the older import paths and CLI entrypoints
- delegate to the newer layered modules

These files are wrappers, not the primary implementation.

## Frontend Structure

The frontend lives in `frontend/`.

Key files:

- `frontend/app/page.tsx`
- `frontend/app/components/Chat.tsx`
- `frontend/app/components/Navbar.tsx`
- `frontend/app/lib/websocket.ts`

Responsibilities:

- render the chat interface
- maintain message and connection state
- send questions over WebSocket
- display status updates from the backend
- show final answers and local history

## Folder Map

The repository is organized so transport, workflow logic, RAG processing, and external integrations stay separate.

```text
frontend/
  app/components/Chat.tsx
    -> sends questions and renders answers/status updates

backend/app/api/
  app.py
    -> HTTP/WebSocket transport layer

backend/app/core/
  orchestrator/legal_rag.py
    -> main legal RAG workflow
  domain/models.py
    -> internal data structures

backend/app/rag/
  ingestion/pdf_loader.py
    -> PDF discovery and extraction
  chunking/legal_chunker.py
    -> legal-aware chunking and metadata extraction

backend/app/adapters/
  llm/openai_adapter.py
    -> OpenAI integration
  embeddings/huggingface_adapter.py
    -> embedding model integration
  vector_store/chroma_store.py
    -> ChromaDB integration

backend/app/shared/
  config.py
    -> environment/config loading
  runtime.py
    -> runtime/logging configuration

backend/app/services/
  *.py
    -> legacy compatibility wrappers
```

### Folder Intent

- `api/`: how requests enter and responses leave the backend
- `core/`: the application brain and workflow decisions
- `rag/`: document ingestion and chunk preparation logic
- `adapters/`: integration code for external services and vendors
- `shared/`: cross-cutting configuration and runtime utilities
- `services/`: old entrypoints preserved for compatibility

### Request Flow

```text
Frontend question
  -> backend/app/api/app.py
  -> backend/app/core/orchestrator/legal_rag.py
  -> backend/app/adapters/vector_store/chroma_store.py
  -> backend/app/adapters/llm/openai_adapter.py
  -> final answer
  -> backend/app/api/app.py
  -> frontend
```

## Runtime Flow

### 1. Ingestion Flow

The ingestion path is triggered through:

- `python -m app.services.ingester --rebuild`

Flow:

1. Resolve the configured PDF path or discover a PDF at the project root.
2. Extract page text with `pypdf`.
3. Normalize and chunk the text.
4. Generate embeddings with the sentence-transformer model.
5. Store chunk text, metadata, and embeddings in ChromaDB.

### 2. Query Flow

The query path is triggered through the WebSocket endpoint:

- `ws://localhost:8001/ws`

Flow:

1. Frontend sends a JSON payload containing `question`.
2. Backend emits staged status messages.
3. Orchestrator retrieves candidate chunks from ChromaDB.
4. Retrieval critique checks whether the results are usable.
5. If retrieval is acceptable, the system attempts answer generation with OpenAI.
6. If OpenAI is unavailable due to auth or quota, the system returns a retrieval-only answer.
7. Backend sends:
   - `final_answer`
   - source previews
   - completion status

## Data Model

The system works with three main internal record types.

### RawDocumentPage

Represents a single extracted PDF page.

Fields:

- `source`
- `title`
- `page`
- `total_pages`
- `text`

### ChunkRecord

Represents a processed chunk ready for storage.

Fields:

- `content`
- `metadata`

Metadata typically includes:

- `source`
- `title`
- `document_type`
- `page`
- `total_pages`
- `chunk_index`
- `total_chunks`
- `content_length`
- `section`
- `tags`

### RetrievedChunk

Represents a retrieved result from ChromaDB.

Fields:

- `text`
- `metadata`
- `score`

## Persistence

The vector store is ChromaDB, stored locally under:

- `backend/chroma_db`

The active collection defaults to:

- `legal_docs`

This is generated state, not source code.

## Configuration

Main runtime configuration is loaded from `backend/.env`.

Important variables:

- `OPENAI_API_KEY`
- `PORT`
- `FRONTEND_URL`
- `CHROMA_PERSIST_DIRECTORY`
- `LEGAL_DOCUMENT_PATH`
- `DOCUMENT_COLLECTION_NAME`
- `OPENAI_GENERATOR_MODEL`
- `OPENAI_CRITIC_FAST_MODEL`
- `OPENAI_CRITIC_STRICT_MODEL`

## Design Choices

This codebase intentionally uses a lightweight version of the guideline structure.

Current choices:

- one main orchestrator instead of many small use-case classes
- thin adapters for external services
- thin compatibility wrappers to avoid breaking current commands
- minimal indirection where extra abstractions would not add much value yet

This keeps the code organized without turning the project into a full framework.

## Current Limitations

- Chroma telemetry warnings can still appear at runtime.
- Broad legal questions still depend heavily on chunk quality and metadata precision.
- If the OpenAI project has no usable quota, the system runs in retrieval-only degraded mode.

## Recommended Next Architectural Improvements

1. Move status emission from simulated sleeps to real orchestrator step callbacks.
2. Improve top-level legal retrieval for broad scope and overview questions.
3. Add a dedicated `docs/decisions/` area for architecture decisions and tradeoffs.
4. Gradually remove compatibility wrappers once the new module layout is fully adopted.
