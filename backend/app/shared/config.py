from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class AppSettings:
    project_root: Path
    persist_directory: str
    document_collection_name: str
    chroma_telemetry: bool
    frontend_url: str
    host: str
    port: int
    legal_document_path: Path | None
    openai_api_key: str
    generator_model: str
    critic_fast_model: str
    critic_strict_model: str
    similarity_threshold: float
    max_reflections: int
    max_refinements: int
    min_score_delta: float
    embedding_model_name: str


def load_settings() -> AppSettings:
    project_root = Path(__file__).resolve().parents[3]
    configured_document = os.getenv("LEGAL_DOCUMENT_PATH")
    legal_document_path = (project_root / configured_document).resolve() if configured_document else None
    generator_model = os.getenv("OPENAI_GENERATOR_MODEL", "gpt-4o-mini")
    return AppSettings(
        project_root=project_root,
        persist_directory=os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db"),
        document_collection_name=os.getenv("DOCUMENT_COLLECTION_NAME", "legal_docs"),
        chroma_telemetry=os.getenv("CHROMADB_TELEMETRY", "False").lower() == "true",
        frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8001")),
        legal_document_path=legal_document_path,
        openai_api_key=os.getenv("OPENAI_API_KEY") or os.getenv("OPEN_AI") or "",
        generator_model=generator_model,
        critic_fast_model=os.getenv("OPENAI_CRITIC_FAST_MODEL", generator_model),
        critic_strict_model=os.getenv("OPENAI_CRITIC_STRICT_MODEL", generator_model),
        similarity_threshold=float(os.getenv("SIMILARITY_THRESHOLD", "0.70")),
        max_reflections=int(os.getenv("MAX_REFLECTIONS", "2")),
        max_refinements=int(os.getenv("MAX_REFINEMENTS", "2")),
        min_score_delta=float(os.getenv("MIN_SCORE_DELTA", "1.0")),
        embedding_model_name=os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"),
    )

