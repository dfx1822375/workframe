from workframe.model import Document, Section
from workframe.paginate import paginate_document, paginate_document_chunks


def test_paginate_document_splits_lines_into_pages():
    document = Document(
        title="book",
        source_format="txt",
        sections=[Section(title="One", paragraphs=["alpha beta gamma delta"])],
    )

    pages = paginate_document(document, width=10, height=2)

    assert len(pages) == 2


def test_paginate_document_chunks_preserve_section_title():
    document = Document(
        title="book",
        source_format="txt",
        sections=[Section(title="One", paragraphs=["alpha beta gamma delta"])],
    )
    chunks = paginate_document_chunks(document, width=10, height=2)
    assert chunks[0].section_title == "One"
