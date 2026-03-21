from app.core.domain.models import RawDocumentPage
from app.rag.chunking.legal_chunker import LegalChunker


def test_chunker_extracts_legal_structure_metadata() -> None:
    page = RawDocumentPage(
        source="unit-test.pdf",
        title="Sample Legal Document",
        page=2,
        total_pages=10,
        text=(
            "BOOK I\n"
            "TITLE I General Provisions\n"
            "CHAPTER I Traders\n"
            "Section 1 Scope\n"
            "Article 15 Right of Married Persons to carry on Trade\n"
            "A married person may carry on trade in accordance with the law.\n"
        ),
    )

    chunker = LegalChunker(chunk_size=500, chunk_overlap=0)
    chunks = chunker.process([page])

    assert chunks
    metadata = chunks[0].metadata
    assert metadata["book"] == "BOOK I"
    assert metadata["title_heading"] == "TITLE I General Provisions"
    assert metadata["chapter"] == "CHAPTER I Traders"
    assert metadata["section_heading"] == "Section 1 Scope"
    assert metadata["article_number"] == "15"
    assert metadata["article_label"].startswith("Article 15")
    assert metadata["citation_label"].endswith("(page 2)")
