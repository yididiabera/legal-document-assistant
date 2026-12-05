import logging
import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader

from app.core.domain.models import RawDocumentPage

logger = logging.getLogger(__name__)


def _ocr_page(
    document_path: Path, page_number: int, renderer: str, ocr_engine: str
) -> str:
    page = str(page_number)
    image = subprocess.run(
        [
            renderer, "-f", page, "-l", page, "-singlefile",
            "-scale-to", "2400", "-png", str(document_path.resolve()),
        ],
        check=True,
        capture_output=True,
        timeout=30,
    ).stdout
    result = subprocess.run(
        [ocr_engine, "stdin", "stdout", "-l", "eng"],
        input=image,
        check=True,
        capture_output=True,
        timeout=30,
    )
    return result.stdout.decode("utf-8").strip()


def discover_pdf(project_root: Path, configured_path: Path | None = None) -> Path | None:
    if configured_path:
        return configured_path
    return next(project_root.glob("*.pdf"), None)


def load_pdf_pages(document_path: Path) -> list[RawDocumentPage]:
    if not document_path.exists():
        raise FileNotFoundError("No legal PDF found. Put the PDF in the project root or set LEGAL_DOCUMENT_PATH.")

    reader = PdfReader(str(document_path))
    renderer = shutil.which("pdftoppm")
    ocr_engine = shutil.which("tesseract")
    total_pages = len(reader.pages)
    pages: list[RawDocumentPage] = []
    skipped_pages: list[int] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text and renderer and ocr_engine:
            try:
                text = _ocr_page(document_path, index, renderer, ocr_engine)
            except (OSError, subprocess.SubprocessError) as exc:
                logger.warning("OCR failed on PDF page %d (%s).", index, type(exc).__name__)
        if not text:
            skipped_pages.append(index)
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
        if not renderer or not ocr_engine:
            raise ValueError(
                "PDF text extraction produced no content. To read scanned PDFs, "
                "install Poppler and Tesseract with English language data."
            )
        raise ValueError("PDF text extraction and OCR produced no content.")
    if skipped_pages:
        logger.warning("No text extracted from PDF pages %s.", skipped_pages)
    return pages

