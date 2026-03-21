# Agent Guide

## What Is This

An Agentic RAG system. Python 3.11+, FastAPI, Pydantic v2.

## Repo Structure

```
repo/
  apps/
    api/                    # FastAPI endpoints, auth, DI wiring
    worker/                 # Background jobs (ingestion, indexing)
    ui/                     # Frontend

  packages/
    core/
      domain/               # Entities, value objects (Document, Chunk, Query, Answer)
      ports/                # Abstract interfaces that adapters implement
      use_cases/            # Application logic (AnswerQuery, IngestDocument)
      orchestrator/         # Composes agents + RAG into workflows
      tests/

    rag/
      ingestion/            # Document loading & extraction
      chunking/             # Chunk strategies
      query/                # Query rewriting, expansion
      retrieval/            # Vector/hybrid search
      reranking/            # Cross-encoder reranking
      synthesis/            # Answer generation with citations
      evaluation/           # Quality metrics
      tests/

    agents/
      tools/                # Atomic tool definitions
      skills/               # Composed multi-step behaviors
      policies/             # Guardrails, routing, fallbacks
      memory/               # Conversation + long-term memory
      tests/

    adapters/
      llm/                  # OpenAI, Anthropic, Ollama
      embeddings/           # Embedding model adapters
      vector_store/         # Qdrant, Pinecone, pgvector
      document_store/       # PostgreSQL, MongoDB
      cache/                # Response & embedding cache
      queue/                # Redis, RabbitMQ
      telemetry/            # Tracing, observability
      tests/

    shared/
      config/               # Env loading, settings
      errors/               # Base exception classes
      types/                # Shared types (IDs, pagination)

  knowledge/
    sources/                # Seed data (PDFs, markdown, JSONL)

  tests/
    e2e/                    # Full system tests only
    fixtures/               # Shared test data

  docs/
    architecture/
    decisions/

  scripts/
  ops/
    local/
    deploy/
```

---

## Import Rules (THE LAW)

**Dependencies flow DOWN. Never up, never sideways.**

```
apps/           → can import: everything (wires it all via DI)
adapters/       → can import: core/ports, shared
core/           → can import: rag, agents, core/domain, shared
rag/            → can import: core/domain, core/ports, shared
agents/         → can import: core/domain, core/ports, shared
shared/         → can import: NOTHING (stdlib only)
core/domain/    → can import: NOTHING (stdlib only)
```

### Three Rules That Matter Most

1. **`rag/` and `agents/` NEVER import each other.** The orchestrator wires them together.
2. **`rag/` and `agents/` NEVER import from `adapters/`.** They use port interfaces instead.
3. **`shared/` has ZERO business logic.** Only config, base errors, and simple types.

### When You Need Cross-Package Communication

- Agent needs RAG search → create a tool in `agents/tools/` that accepts a callable port. Orchestrator injects the real implementation.
- RAG needs an LLM → accept an `LLMPort` parameter. Orchestrator or app injects the adapter.

---

## Where Things Go

| "I need to add..."               | Put it in...                                                        |
| -------------------------------- | ------------------------------------------------------------------- |
| A new entity (Document, Chunk)   | `core/domain/`                                                      |
| An interface for a service       | `core/ports/`                                                       |
| A use case (AnswerQuery)         | `core/use_cases/`                                                   |
| A workflow combining agent + RAG | `core/orchestrator/`                                                |
| Chunking logic                   | `rag/chunking/`                                                     |
| A new retrieval strategy         | `rag/retrieval/`                                                    |
| A new agent tool                 | `agents/tools/`                                                     |
| An agent guardrail               | `agents/policies/`                                                  |
| OpenAI integration               | `adapters/llm/`                                                     |
| Qdrant integration               | `adapters/vector_store/`                                            |
| A prompt template                | **Next to the code that uses it** (e.g. `rag/synthesis/prompts.py`) |
| Env vars / settings              | `shared/config/`                                                    |
| A base error class               | `shared/errors/`                                                    |

---

## Prompts

Prompts live **next to the code that calls them**. Never in a global folder.

```
✅ packages/rag/synthesis/prompts.py
✅ packages/agents/policies/prompts.py
❌ packages/prompts/
❌ prompts/
```

---

## Tests

- **Unit & integration tests** → inside each package's `tests/` folder
- **E2E tests** → root `tests/e2e/` (full system, cross-boundary)

---

## Commands

```bash
pytest packages/                    # unit + integration tests
pytest tests/e2e/                   # e2e tests
ruff check . --fix                  # lint
ruff format .                       # format
mypy packages/                      # type check
uvicorn apps.api.main:app --reload  # run API
```
