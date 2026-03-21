import json
import os
import shutil
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Optional

from dotenv import load_dotenv
from pydantic import BaseModel

from app.adapters.embeddings.huggingface_adapter import HuggingFaceEmbeddingAdapter
from app.adapters.llm.openai_adapter import OpenAIAdapter
from app.adapters.vector_store.chroma_store import ChromaChunkStore
from app.rag.chunking.legal_chunker import LegalChunker
from app.rag.ingestion.pdf_loader import discover_pdf, load_pdf_pages
from app.shared.config import load_settings
from app.shared.runtime import configure_runtime

env_path = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(dotenv_path=env_path)
configure_runtime()


class RetrievalCritiqueResponse(BaseModel):
    relevance_score: int
    verdict: str
    reasoning: str
    improvement: str = ""


class CritiqueScores(BaseModel):
    relevance: int
    grounding: int
    completeness: int
    tone: int


class AnswerCritiqueResponse(BaseModel):
    scores: CritiqueScores
    average_score: float
    reasoning: str
    refinement_instruction: str = ""


class StructuredAnswerResponse(BaseModel):
    answer: str
    explanation: str
    short_chain_of_thought: str = ""


class LegalRAGOrchestrator:
    def __init__(self):
        self.settings = load_settings()
        self.chunker = LegalChunker()
        self._embedding_adapter = None
        self._vector_store = None
        self._llm = None

    @property
    def embedding_adapter(self):
        if self._embedding_adapter is None:
            self._embedding_adapter = HuggingFaceEmbeddingAdapter(self.settings.embedding_model_name)
        return self._embedding_adapter

    @property
    def vector_store(self):
        if self._vector_store is None:
            self._vector_store = ChromaChunkStore(
                persist_dir=self.settings.persist_directory,
                collection_name=self.settings.document_collection_name,
                anonymized_telemetry=self.settings.chroma_telemetry,
                embedding_adapter=self.embedding_adapter,
            )
        return self._vector_store

    @property
    def llm(self):
        if self._llm is None:
            self._llm = OpenAIAdapter(self.settings.openai_api_key)
        return self._llm

    def load_pages(self, document_path: str | None = None):
        configured = Path(document_path).resolve() if document_path else self.settings.legal_document_path
        resolved = discover_pdf(self.settings.project_root, configured)
        if not resolved:
            raise FileNotFoundError("No legal PDF found. Put the PDF in the project root or set LEGAL_DOCUMENT_PATH.")
        return load_pdf_pages(resolved)

    async def ingest_document(self, rebuild: bool = False, document_path: str | None = None) -> int:
        if rebuild and os.path.exists(self.settings.persist_directory):
            shutil.rmtree(self.settings.persist_directory)
        chunks = self.chunker.process(self.load_pages(document_path=document_path))
        await self.vector_store.store(chunks)
        return len(chunks)

    @lru_cache(maxsize=256)
    def maybe_refine_query(self, query: str, top_similarity: Optional[float] = None) -> dict[str, Any]:
        cleaned = (query or "").strip()
        alpha_tokens = [token for token in cleaned.split() if any(char.isalpha() for char in token)]
        if not alpha_tokens:
            return {"status": "nonsense", "query": cleaned, "reason": "No alphabetic tokens"}
        if top_similarity is not None and top_similarity >= self.settings.similarity_threshold:
            return {"status": "valid", "query": cleaned, "reason": "sufficient similarity"}
        if len(cleaned.split()) <= 3:
            return {
                "status": "rewritten",
                "query": f"What does '{cleaned}' mean in this legal document?",
                "reason": "short/ambiguous; domain-focused rewrite",
            }
        return {"status": "valid", "query": cleaned, "reason": "no rewrite needed"}

    def _build_retrieval_only_answer(self, docs: list, reason: str = "") -> dict[str, str]:
        if not docs:
            answer = "I could not find relevant legal-document text for that question."
            if reason:
                answer = f"{answer} {reason}"
            return {"answer": answer, "explanation": "No relevant documentation was retrieved.", "short_chain_of_thought": ""}
        top_doc = docs[0]
        title = self._format_citation(top_doc.metadata)
        source_block = self._build_source_lines(docs[:3])
        answer = "\n\n".join(
            [
                f"Closest retrieved legal text: {title}",
                top_doc.text[:700].strip(),
                source_block,
                reason,
                "Not legal advice.",
            ]
        ).strip()
        return {
            "answer": answer,
            "explanation": "Returned a retrieval-only answer because the OpenAI generation backend was unavailable.",
            "short_chain_of_thought": "",
        }

    def _format_citation(self, metadata: dict[str, Any]) -> str:
        return (
            metadata.get("citation_label")
            or metadata.get("article_label")
            or metadata.get("section_heading")
            or metadata.get("chapter")
            or metadata.get("title")
            or metadata.get("section")
            or "Legal document"
        )

    def _build_source_lines(self, docs: list) -> str:
        if not docs:
            return ""
        lines = ["Citations:"]
        seen: set[str] = set()
        for doc in docs:
            citation = self._format_citation(doc.metadata)
            if citation in seen:
                continue
            seen.add(citation)
            lines.append(f"- {citation}")
        return "\n".join(lines)

    def _ensure_answer_has_citations(self, answer_text: str, docs: list) -> str:
        if not docs:
            return answer_text
        if "Citations:" in answer_text:
            return answer_text
        suffix = self._build_source_lines(docs[:3])
        if not suffix:
            return answer_text
        return f"{answer_text.strip()}\n\n{suffix}\n\nNot legal advice."

    def _emit_status(self, callback: Optional[Callable[[str, str], None]], phase: str, message: str) -> None:
        if callback:
            callback(phase, message)

    def _run_retrieval_critic(self, query: str, docs: list) -> dict[str, Any]:
        docs_preview = [doc.text[:800] for doc in docs[:5]]
        instructions = (
            "You are a retrieval critic for a legal-document assistant. "
            "Score whether the retrieved documents are relevant to the user's question. "
            "If they are weak, suggest a concise legal-document-focused rewrite."
        )
        user_input = f"Question: {query}\nDocsPreview: {json.dumps(docs_preview, indent=2)}"
        try:
            parsed = self.llm.parse(self.settings.critic_fast_model, instructions, user_input, RetrievalCritiqueResponse)
            if parsed:
                return parsed.model_dump()
        except Exception as exc:
            if self.llm.is_auth_error(exc) or self.llm.is_rate_limit_error(exc):
                return {
                    "relevance_score": 7 if docs else 0,
                    "verdict": "relevant" if docs else "irrelevant",
                    "reasoning": "model unavailable; accepted retrieved documents using a fast local fallback",
                    "improvement": "",
                    "model_unavailable": True,
                }

        average = sum(doc.score for doc in docs) / max(1, len(docs))
        verdict = "relevant" if average >= self.settings.similarity_threshold else "irrelevant"
        return {"relevance_score": int(average * 10), "verdict": verdict, "reasoning": "heuristic fallback", "improvement": ""}

    def _run_answer_critic(self, query: str, docs: list, answer_text: str) -> dict[str, Any]:
        docs_preview = [doc.text[:800] for doc in docs[:5]]
        instructions = (
            "You are a meticulous answer critic for a legal-document assistant. "
            "Evaluate the answer against the provided documentation snippets. "
            "Return scores from 0 to 10 and a concise refinement instruction when needed. Prefer page-grounded answers."
        )
        user_input = f"Question: {query}\nDocsPreview: {json.dumps(docs_preview, indent=2)}\nAnswer: {answer_text}"
        parsed = None
        try:
            parsed_model = self.llm.parse(self.settings.critic_fast_model, instructions, user_input, AnswerCritiqueResponse)
            if parsed_model:
                parsed = parsed_model.model_dump()
        except Exception:
            parsed = None

        if not parsed or parsed.get("average_score", 7) < 5:
            try:
                parsed_model = self.llm.parse(self.settings.critic_strict_model, instructions, user_input, AnswerCritiqueResponse)
                if parsed_model:
                    parsed = parsed_model.model_dump()
            except Exception:
                parsed = parsed

        return parsed or {
            "scores": {"relevance": 7, "grounding": 7, "completeness": 6, "tone": 8},
            "average_score": 7.0,
            "reasoning": "fallback",
            "refinement_instruction": "",
        }

    def _generate_answer(self, query: str, docs: list, enable_cot: bool = False) -> dict[str, str]:
        context = "\n\n---\n\n".join([doc.text for doc in docs[:8]])
        cot_instruction = (
            "Include a one-line internal reasoning trace in 'short_chain_of_thought' only if explicitly requested or if the answer must be grounded."
            if enable_cot
            else "Do not include chain-of-thought unless requested."
        )
        instructions = (
            "You are an expert assistant for a legal-document question answering system. "
            "Use only the supplied context. "
            "Answer clearly and precisely. "
            "Cite the controlling article or section and page number from the retrieved context. "
            "If the answer is absent from the document, say that directly. "
            f"{cot_instruction}"
        )
        user_input = (
            f"Context:\n{context}\n\nQuestion:\n{query}\n\n"
            "Explain the legal point with clarity and precision. "
            "Quote or paraphrase only from the provided document context. "
            "End with a short 'Citations:' list using the provided article or section labels and page numbers. "
            "Do not present the answer as legal advice. "
            "Conclude with a short plain-language summary."
        )
        try:
            parsed = self.llm.parse(self.settings.generator_model, instructions, user_input, StructuredAnswerResponse)
            if parsed:
                return {
                    "answer": self._ensure_answer_has_citations(parsed.answer.strip(), docs),
                    "explanation": parsed.explanation.strip(),
                    "short_chain_of_thought": parsed.short_chain_of_thought.strip(),
                    "generation_mode": "model",
                }
        except Exception as exc:
            if self.llm.is_auth_error(exc):
                response = self._build_retrieval_only_answer(docs, "OpenAI rejected the configured API key, so this answer was assembled directly from retrieved documentation.")
                response["generation_mode"] = "retrieval_only"
                return response
            if self.llm.is_rate_limit_error(exc):
                response = self._build_retrieval_only_answer(docs, "OpenAI rate limits or quota blocked generation, so this answer was assembled directly from retrieved documentation.")
                response["generation_mode"] = "retrieval_only"
                return response

        response = self.llm.create(
            self.settings.generator_model,
            "Answer concisely using only the provided legal-document context. Include a short 'Citations:' list using article or section labels and page numbers, and avoid giving legal advice.",
            f"Question: {query}\nContext: {context}",
        )
        return {
            "answer": self._ensure_answer_has_citations((response.output_text or "").strip(), docs),
            "explanation": "",
            "short_chain_of_thought": "",
            "generation_mode": "model",
        }

    def process_query(
        self,
        query: str,
        filters: Optional[dict[str, Any]] = None,
        enable_cot: bool = False,
        progress_callback: Optional[Callable[[str, str], None]] = None,
    ) -> dict[str, Any]:
        self._emit_status(progress_callback, "retrieval", "Retrieving relevant passages from the legal document...")
        initial_candidates = self.vector_store.query(query, n_results=5, filters=filters)
        top_similarity = initial_candidates[0].score if initial_candidates else 0.0
        refinement = self.maybe_refine_query(query, top_similarity=top_similarity)
        if refinement["status"] == "nonsense":
            return {"answer": "Your query appears to be invalid or nonsensical. Please rephrase.", "reason": refinement.get("reason")}
        if refinement["status"] == "rewritten":
            query = refinement["query"]
            self._emit_status(progress_callback, "rewrite", f"Refined the query to improve legal retrieval: {query}")

        docs = []
        previous_relevance = None
        for _ in range(self.settings.max_reflections):
            self._emit_status(progress_callback, "retrieval", "Searching the indexed legal document...")
            docs = self.vector_store.query(query, n_results=8, filters=filters)
            if not docs:
                break
            self._emit_status(progress_callback, "critique", "Evaluating whether the retrieved passages match the question...")
            critique = self._run_retrieval_critic(query, docs)
            relevance_score = critique.get("relevance_score", 0)
            if critique.get("model_unavailable"):
                self._emit_status(progress_callback, "generation", "Model unavailable. Returning a retrieval-grounded answer directly.")
                answer = self._build_retrieval_only_answer(
                    docs,
                    "OpenAI quota or authentication blocked answer generation, so this answer was assembled directly from retrieved legal text.",
                )
                return {**answer, "question": query, "docs_used": [doc.as_dict() for doc in docs]}
            if relevance_score >= 7:
                break
            if previous_relevance is not None and abs(relevance_score - previous_relevance) < self.settings.min_score_delta:
                break
            query = critique.get("improvement") or f"{query} in this legal document"
            self._emit_status(progress_callback, "rewrite", f"Adjusting retrieval query: {query}")
            previous_relevance = relevance_score

        if not docs:
            return {"answer": "Unable to find relevant legal-document text for your query.", "question": query}

        self._emit_status(progress_callback, "generation", "Generating a grounded answer from the retrieved legal passages...")
        generated = self._generate_answer(query, docs, enable_cot=enable_cot)
        if generated.get("generation_mode") == "retrieval_only":
            return {**generated, "question": query, "docs_used": [doc.as_dict() for doc in docs]}

        answer_text = generated.get("answer", "")
        explanation = generated.get("explanation", "")
        short_chain_of_thought = generated.get("short_chain_of_thought", "")
        previous_average = None
        for _ in range(self.settings.max_refinements):
            self._emit_status(progress_callback, "critique", "Checking the draft answer for grounding and completeness...")
            critique = self._run_answer_critic(query, docs, answer_text)
            average_score = float(critique.get("average_score", 7.0))
            if average_score >= 7:
                break
            if previous_average is not None and abs(average_score - previous_average) < self.settings.min_score_delta:
                break
            instruction = critique.get("refinement_instruction") or "Improve factual grounding and completeness using sources."
            self._emit_status(progress_callback, "refinement", f"Refining the answer: {instruction}")
            generated = self._generate_answer(
                f"{query}\n\nRefine the answer. Instruction: {instruction}",
                docs,
                enable_cot=enable_cot or average_score < 7,
            )
            answer_text = generated.get("answer", "")
            explanation = generated.get("explanation", "")
            short_chain_of_thought = generated.get("short_chain_of_thought", "")
            previous_average = average_score

        self._emit_status(progress_callback, "complete", "Final answer ready.")
        return {
            "answer": answer_text,
            "explanation": explanation,
            "short_chain_of_thought": short_chain_of_thought,
            "question": query,
            "docs_used": [doc.as_dict() for doc in docs],
        }


rag_agent = LegalRAGOrchestrator()
