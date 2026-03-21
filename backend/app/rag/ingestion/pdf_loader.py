from pathlib import Path

from pypdf import PdfReader

from app.core.domain.models import RawDocumentPage


def discover_pdf(project_root: Path, configured_path: Path | None = None) -> Path | None:
    if configured_path:
        return configured_path
    return next(project_root.glob("*.pdf"), None)


def load_pdf_pages(document_path: Path) -> list[RawDocumentPage]:
    if not document_path.exists():
        raise FileNotFoundError("No legal PDF found. Put the PDF in the project root or set LEGAL_DOCUMENT_PATH.")

    reader = PdfReader(str(document_path))
    total_pages = len(reader.pages)
    pages: list[RawDocumentPage] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        pages.append(
            RawDocumentPage(
                source=str(document_path.resolve()),
                title=document_path.stem.replace("-", " "),
                page=index,
                total_pages=total_pages,
                text=text,
            )
        )
    if not pages:
        raise ValueError("PDF text extraction produced no content.")
    return pages

