"""Compatibility wrapper for the new orchestrator-based ingestion flow."""

import argparse
import asyncio
import logging
import sys

from dotenv import load_dotenv

from app.core.orchestrator.legal_rag import LegalRAGOrchestrator
from app.shared.config import load_settings

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class LegalDocumentIngester:
    def __init__(self, document_path: str | None = None):
        self.document_path = document_path
        self.settings = load_settings()
        self.persist_directory = self.settings.persist_directory
        self.orchestrator = LegalRAGOrchestrator()

    def _load_pdf_pages(self) -> list[dict]:
        pages = self.orchestrator.load_pages(document_path=self.document_path)
        return [
            {
                "source": page.source,
                "title": page.title,
                "page": page.page,
                "total_pages": page.total_pages,
                "text": page.text,
            }
            for page in pages
        ]

    async def ingest_all_documentation(self, rebuild: bool = False) -> bool:
        try:
            count = await self.orchestrator.ingest_document(rebuild=rebuild, document_path=self.document_path)
            logger.info("Ingestion completed successfully. Processed %s chunks.", count)
            return True
        except Exception as exc:
            logger.error("Error during ingestion: %s", exc)
            return False


def main():
    parser = argparse.ArgumentParser(description="Ingest a local legal PDF into ChromaDB")
    parser.add_argument("--rebuild", action="store_true", help="Delete existing database and rebuild from scratch")
    parser.add_argument("--document", help="Optional path to a PDF document")
    args = parser.parse_args()

    ingester = LegalDocumentIngester(document_path=args.document)

    async def run():
        success = await ingester.ingest_all_documentation(rebuild=args.rebuild)
        sys.exit(0 if success else 1)

    asyncio.run(run())


if __name__ == "__main__":
    main()
