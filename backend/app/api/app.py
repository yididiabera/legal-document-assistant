"""FastAPI app with WebSocket streaming for the Legal Document Assistant."""

import asyncio
import json
import logging
from functools import partial
from typing import Any, Dict, Iterable

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.orchestrator.legal_rag import rag_agent
from app.shared.config import load_settings
from app.shared.runtime import configure_runtime

configure_runtime()
load_dotenv()
settings = load_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Legal Document Assistant API",
    description="Real-time citation-aware agentic RAG API for legal document question answering",
    version="1.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info("Client %s connected", client_id)

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info("Client %s disconnected", client_id)

    async def safe_send(self, client_id: str, message: Dict[str, Any]):
        websocket = self.active_connections.get(client_id)
        if not websocket:
            return
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as exc:
            logger.warning("Failed to send to %s: %s", client_id, exc)
            self.disconnect(client_id)


ws_manager = WebSocketManager()


def compact_sources(docs: Iterable[dict[str, Any]]) -> list[dict[str, str]]:
    sources = []
    for doc in docs:
        try:
            text = str(doc.get("text", "") or "")
            preview = text[:220] + ("..." if len(text) > 220 else "")
            metadata = doc.get("metadata", {})
            title = (
                metadata.get("citation_label")
                or metadata.get("article_label")
                or metadata.get("section_heading")
                or metadata.get("chapter")
                or metadata.get("title")
                or metadata.get("section")
                or "Legal document"
            )
            page = metadata.get("page")
            if page and "page " not in title.lower():
                title = f"{title} (page {page})"
            sources.append({"title": title, "preview": preview})
        except Exception:
            continue
    return sources


async def send_status(client_id: str, message: str, phase: str = "thinking"):
    await ws_manager.safe_send(client_id, {"type": "status", "payload": {"phase": phase, "message": message}})


async def process_rag_query(client_id: str, question: str):
    loop = asyncio.get_running_loop()
    try:
        await send_status(client_id, "Initializing agent and preparing context...", phase="init")

        def progress_callback(phase: str, message: str):
            asyncio.run_coroutine_threadsafe(send_status(client_id, message, phase=phase), loop)

        result = await loop.run_in_executor(None, partial(rag_agent.process_query, question, None, False, progress_callback))
        await ws_manager.safe_send(
            client_id,
            {
                "type": "final_answer",
                "payload": {
                    "answer": result.get("answer", ""),
                    "explanation": result.get("explanation", ""),
                    "sources": compact_sources(result.get("docs_used", [])),
                },
            },
        )
        await send_status(client_id, "Done!", phase="complete")
    except Exception as exc:
        logger.exception("Error during RAG processing for %s: %s", client_id, exc)
        await ws_manager.safe_send(client_id, {"type": "error", "payload": {"error": str(exc)}})


@app.get("/")
async def root():
    return {"message": "Legal Document Assistant API is running"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    client_id = f"client_{id(websocket)}"
    try:
        await ws_manager.connect(websocket, client_id)
        await ws_manager.safe_send(client_id, {"type": "connection", "payload": {"message": "Connected"}})
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
                question = str(payload.get("question", "")).strip()
                if not question:
                    await ws_manager.safe_send(client_id, {"type": "error", "payload": {"error": "Question cannot be empty"}})
                    continue
                logger.info("Processing question from %s: %s", client_id, question)
                asyncio.create_task(process_rag_query(client_id, question))
            except json.JSONDecodeError:
                await ws_manager.safe_send(client_id, {"type": "error", "payload": {"error": "Invalid JSON"}})
    except WebSocketDisconnect:
        ws_manager.disconnect(client_id)
    except Exception as exc:
        logger.exception("WebSocket endpoint error for %s: %s", client_id, exc)
        ws_manager.disconnect(client_id)
