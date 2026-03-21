from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RawDocumentPage:
    source: str
    title: str
    page: int
    total_pages: int
    text: str


@dataclass(frozen=True)
class ChunkRecord:
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"text": self.text, "metadata": self.metadata, "score": self.score}
