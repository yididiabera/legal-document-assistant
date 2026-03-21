"""Compatibility wrapper for the new legal chunker."""

from langchain_core.documents import Document

from app.core.domain.models import RawDocumentPage
from app.rag.chunking.legal_chunker import LegalChunker


class LegalDocumentProcessor:
    def __init__(self, chunk_size: int = 1200, chunk_overlap: int = 200):
        self.chunker = LegalChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    def process(self, raw_docs: list[dict]) -> list[Document]:
        pages = [
            RawDocumentPage(
                source=doc.get("source", ""),
                title=doc.get("title", "Legal document"),
                page=int(doc.get("page", 0)),
                total_pages=int(doc.get("total_pages", 0)),
                text=doc.get("text", ""),
            )
            for doc in raw_docs
        ]
        return [
            Document(page_content=chunk.content, metadata=chunk.metadata)
            for chunk in self.chunker.process(pages)
        ]
