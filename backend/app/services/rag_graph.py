"""Compatibility wrapper for the new orchestrator layer."""

from dotenv import load_dotenv

from app.core.orchestrator.legal_rag import LegalRAGOrchestrator, rag_agent

load_dotenv()


def process_query(query: str, filters=None, enable_cot: bool = False):
    return rag_agent.process_query(query, filters=filters, enable_cot=enable_cot)


class RAGAgent(LegalRAGOrchestrator):
    pass
