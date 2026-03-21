import hashlib
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.domain.models import ChunkRecord, RawDocumentPage


class LegalChunker:
    def __init__(self, chunk_size: int = 1200, chunk_overlap: int = 200):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        self.header_patterns = {
            "book": re.compile(r"^book\s+([ivxlcdm0-9]+)\b[:.) -]*(.*)$", flags=re.IGNORECASE),
            "title": re.compile(r"^title\s+([ivxlcdm0-9]+)\b[:.) -]*(.*)$", flags=re.IGNORECASE),
            "chapter": re.compile(r"^chapter\s+([ivxlcdm0-9]+)\b[:.) -]*(.*)$", flags=re.IGNORECASE),
            "section": re.compile(r"^section\s+([ivxlcdm0-9]+)\b[:.) -]*(.*)$", flags=re.IGNORECASE),
            "article": re.compile(r"^article\s+([0-9]+[a-zA-Z-]*)\b[:.) -]*(.*)$", flags=re.IGNORECASE),
        }

    def process(self, pages: list[RawDocumentPage]) -> list[ChunkRecord]:
        chunks: list[ChunkRecord] = []
        seen_hashes: set[str] = set()
        for page in pages:
            content = self._normalize(page.text)
            if len(content) <= 100:
                continue
            segments = self._split_page_into_segments(content)
            total_segments = max(1, len(segments))
            for segment_index, segment in enumerate(segments):
                split_chunks = self.splitter.split_text(segment["text"])
                for chunk_index, chunk in enumerate(split_chunks):
                    chunk_hash = hashlib.md5(chunk.encode("utf-8")).hexdigest()
                    if chunk_hash in seen_hashes:
                        continue
                    seen_hashes.add(chunk_hash)
                    metadata = {
                        "source": page.source,
                        "title": page.title,
                        "document_type": "legal_pdf",
                        "page": page.page,
                        "total_pages": page.total_pages,
                        "segment_index": segment_index,
                        "total_segments": total_segments,
                        "chunk_index": chunk_index,
                        "total_chunks": len(split_chunks),
                        "content_length": len(chunk),
                        "section": segment["section"],
                        "book": segment["context"]["book"],
                        "title_heading": segment["context"]["title"],
                        "chapter": segment["context"]["chapter"],
                        "section_heading": segment["context"]["section"],
                        "article_label": segment["context"]["article_label"],
                        "article_number": segment["context"]["article_number"],
                        "citation_label": self._build_citation_label(page.page, segment["context"]),
                        "tags": '["legal"]',
                    }
                    chunks.append(ChunkRecord(content=chunk, metadata=metadata))
        return chunks

    def _normalize(self, text: str) -> str:
        text = text.replace("\x00", " ")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _split_page_into_segments(self, text: str) -> list[dict]:
        segments: list[dict] = []
        current_context = {"book": "", "title": "", "chapter": "", "section": "", "article_label": "", "article_number": ""}
        current_lines: list[str] = []
        current_header = "unknown"

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            parsed = self._parse_header(line)
            if parsed:
                if current_lines:
                    segments.append(
                        {
                            "text": "\n".join(current_lines).strip(),
                            "section": current_header,
                            "context": current_context.copy(),
                        }
                    )
                    current_lines = []
                current_context = self._update_context(current_context, parsed["kind"], parsed["label"], parsed["number"])
                current_header = parsed["label"]
            current_lines.append(line)

        if current_lines:
            segments.append(
                {
                    "text": "\n".join(current_lines).strip(),
                    "section": current_header,
                    "context": current_context.copy(),
                }
            )

        return self._merge_short_segments([segment for segment in segments if segment["text"]])

    def _parse_header(self, line: str) -> dict | None:
        if len(line) > 180:
            return None
        for kind, pattern in self.header_patterns.items():
            match = pattern.match(line)
            if match:
                number = match.group(1).strip()
                tail = self._clean_header_tail((match.group(2) or ""))
                label = f"{kind.title()} {number}"
                if tail:
                    label = f"{label} - {tail}"
                return {"kind": kind, "number": number, "label": label}
        return None

    def _update_context(self, context: dict, kind: str, label: str, number: str) -> dict:
        updated = context.copy()
        if kind == "book":
            updated["book"] = label
            updated["title"] = ""
            updated["chapter"] = ""
            updated["section"] = ""
            updated["article_label"] = ""
            updated["article_number"] = ""
        elif kind == "title":
            updated["title"] = label
            updated["chapter"] = ""
            updated["section"] = ""
            updated["article_label"] = ""
            updated["article_number"] = ""
        elif kind == "chapter":
            updated["chapter"] = label
            updated["section"] = ""
            updated["article_label"] = ""
            updated["article_number"] = ""
        elif kind == "section":
            updated["section"] = label
            updated["article_label"] = ""
            updated["article_number"] = ""
        elif kind == "article":
            updated["article_label"] = label
            updated["article_number"] = number
        return updated

    def _build_citation_label(self, page: int, context: dict) -> str:
        parts = [context["article_label"] or context["section"] or context["chapter"] or context["title"] or context["book"]]
        parts = [part for part in parts if part]
        if parts:
            return f"{parts[0]} (page {page})"
        return f"Page {page}"

    def _clean_header_tail(self, tail: str) -> str:
        tail = tail.strip(" -:.")
        tail = re.sub(r"\s{2,}", " ", tail)
        tail = re.sub(r"\s+\d{1,3}$", "", tail)
        tail = re.sub(r"\s+[ivxlcdm]{1,6}$", "", tail, flags=re.IGNORECASE)
        return tail.strip(" -:.")

    def _merge_short_segments(self, segments: list[dict]) -> list[dict]:
        if not segments:
            return segments

        merged: list[dict] = []
        for segment in segments:
            is_short_header = len(segment["text"]) < 80 and "\n" not in segment["text"]
            is_article_segment = bool(segment["context"].get("article_number"))
            if is_short_header:
                if is_article_segment:
                    merged.append(segment.copy())
                    continue
                if merged:
                    merged[-1]["text"] = f"{merged[-1]['text']}\n{segment['text']}".strip()
                    continue
                merged.append(segment.copy())
                continue

            if merged and len(merged[-1]["text"]) < 80 and not merged[-1]["context"].get("article_number"):
                segment = {
                    "text": f"{merged[-1]['text']}\n{segment['text']}".strip(),
                    "section": segment["section"],
                    "context": segment["context"],
                }
                merged.pop()
            merged.append(segment)

        return merged
