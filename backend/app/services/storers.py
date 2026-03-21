"""Compatibility wrapper for the new vector-store adapter."""

from langchain_core.documents import Document

from app.adapters.embeddings.huggingface_adapter import HuggingFaceEmbeddingAdapter
from app.adapters.vector_store.chroma_store import ChromaChunkStore
from app.core.domain.models import ChunkRecord
from app.shared.config import load_settings


class LegalDocumentStorer:
    def __init__(self, persist_dir: str = "./chroma_db", model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        settings = load_settings()
        self.store_adapter = ChromaChunkStore(
            persist_dir=persist_dir,
            collection_name=settings.document_collection_name,
            anonymized_telemetry=settings.chroma_telemetry,
            embedding_adapter=HuggingFaceEmbeddingAdapter(model_name),
        )

    async def store(self, documents: list[Document]) -> None:
        chunks = [ChunkRecord(content=document.page_content, metadata=document.metadata) for document in documents]
        await self.store_adapter.store(chunks)
