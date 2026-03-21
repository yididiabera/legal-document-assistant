from typing import Any
import re

import chromadb
from chromadb.config import Settings

from app.core.domain.models import ChunkRecord, RetrievedChunk


class ChromaChunkStore:
    def __init__(self, persist_dir: str, collection_name: str, anonymized_telemetry: bool, embedding_adapter):
        self.embedding_adapter = embedding_adapter
        self.collection = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=anonymized_telemetry),
        ).get_or_create_collection(name=collection_name)

    async def store(self, chunks: list[ChunkRecord]) -> None:
        ids = [f"doc_{index}" for index in range(len(chunks))]
        texts = [chunk.content for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]
        embeddings = self.embedding_adapter.embed_documents(texts)
        batch_size = 100
        for index in range(0, len(texts), batch_size):
            self.collection.add(
                ids=ids[index : index + batch_size],
                documents=texts[index : index + batch_size],
                metadatas=metadatas[index : index + batch_size],
                embeddings=embeddings[index : index + batch_size],
            )

    def query(self, query_text: str, n_results: int = 5, filters: dict[str, Any] | None = None) -> list[RetrievedChunk]:
        where_clause = {}
        if filters:
            for key, value in filters.items():
                if not isinstance(value, (int, float)):
                    where_clause[key] = value

        article_number = self._extract_article_number(query_text)
        is_scope_query = self._is_scope_query(query_text)
        exact_article_matches = self._query_exact_article_matches(article_number, n_results)
        query_embedding = self.embedding_adapter.embed_query(query_text)
        results = (
            self.collection.query(query_embeddings=[query_embedding], n_results=n_results, where=where_clause)
            if where_clause
            else self.collection.query(query_embeddings=[query_embedding], n_results=n_results)
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0] if "metadatas" in results else [None] * len(documents)
        distances = results.get("distances", [[]])[0] if "distances" in results else [0.0] * len(documents)

        chunks: list[RetrievedChunk] = []
        for text, metadata, distance in zip(documents, metadatas, distances):
            try:
                score = 1.0 - float(distance)
            except Exception:
                score = float(distance) if isinstance(distance, (int, float)) else 0.0
            metadata = metadata or {}
            if article_number and str(metadata.get("article_number", "")).lower() == article_number.lower():
                score += 0.25
            if article_number and article_number.lower() in str(metadata.get("article_label", "")).lower():
                score += 0.1
            if is_scope_query:
                score += self._scope_query_boost(metadata, text)
            chunks.append(RetrievedChunk(text=text, metadata=metadata, score=score))

        if filters and "code_lines_gt" in filters:
            minimum = int(filters["code_lines_gt"])
            chunks = [chunk for chunk in chunks if int(chunk.metadata.get("code_lines", 0)) > minimum]

        combined = self._merge_exact_matches(exact_article_matches, chunks)
        combined.sort(key=lambda chunk: chunk.score, reverse=True)
        return combined[:n_results]

    def _extract_article_number(self, query_text: str) -> str | None:
        match = re.search(r"\barticle\s+([0-9]+[a-zA-Z-]*)\b", query_text or "", flags=re.IGNORECASE)
        if match:
            return match.group(1)
        return None

    def _is_scope_query(self, query_text: str) -> bool:
        query = (query_text or "").lower()
        scope_terms = [
            "what does this document regulate",
            "what does this legal document regulate",
            "what is this document about",
            "what is this legal document about",
            "scope of this document",
            "scope of this code",
            "purpose of this document",
            "what does this code regulate",
            "overview of this document",
        ]
        return any(term in query for term in scope_terms)

    def _scope_query_boost(self, metadata: dict[str, Any], text: str) -> float:
        score = 0.0
        page = int(metadata.get("page", 0) or 0)
        if 1 <= page <= 5:
            score += 0.35
        chapter = str(metadata.get("chapter", "") or "").lower()
        title_heading = str(metadata.get("title_heading", "") or "").lower()
        section = str(metadata.get("section_heading", "") or "").lower()
        content = (text or "").lower()

        if any(term in title_heading for term in ["general", "preliminary", "application", "scope"]):
            score += 0.25
        if any(term in chapter for term in ["general", "preliminary", "application", "traders"]):
            score += 0.15
        if any(term in section for term in ["scope", "application", "general"]):
            score += 0.15
        if any(term in content for term in ["application", "scope", "trade", "trader", "commercial"]):
            score += 0.05
        return score

    def _query_exact_article_matches(self, article_number: str | None, n_results: int) -> list[RetrievedChunk]:
        if not article_number:
            return []

        results = self.collection.get(where={"article_number": article_number}, limit=n_results, include=["documents", "metadatas"])
        documents = results.get("documents", []) or []
        metadatas = results.get("metadatas", []) or []
        matches: list[RetrievedChunk] = []
        for text, metadata in zip(documents, metadatas):
            matches.append(RetrievedChunk(text=text, metadata=metadata or {}, score=2.0))
        return matches

    def _merge_exact_matches(self, exact_matches: list[RetrievedChunk], semantic_matches: list[RetrievedChunk]) -> list[RetrievedChunk]:
        if not exact_matches:
            return semantic_matches

        combined = list(exact_matches)
        seen = {
            (
                match.metadata.get("article_number"),
                match.metadata.get("page"),
                match.metadata.get("chunk_index"),
            )
            for match in exact_matches
        }
        for match in semantic_matches:
            key = (
                match.metadata.get("article_number"),
                match.metadata.get("page"),
                match.metadata.get("chunk_index"),
            )
            if key in seen:
                continue
            combined.append(match)
        return combined
