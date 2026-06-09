from textwrap import wrap
from typing import List

from workframe.model import Document, PageChunk


def paginate_document(document: Document, width: int, height: int) -> List[List[str]]:
    chunks = paginate_document_chunks(document, width=width, height=height)
    return [chunk.lines for chunk in chunks]


def paginate_document_chunks(document: Document, width: int, height: int) -> List[PageChunk]:
    chunks = []

    for section in document.sections:
        lines = [section.title]
        for paragraph in section.paragraphs:
            wrapped = wrap(paragraph, width=width) or [""]
            lines.extend(wrapped)
            lines.append("")
        if lines and lines[-1] == "":
            lines.pop()

        for index in range(0, len(lines), height):
            chunk_lines = lines[index:index + height]
            chunks.append(PageChunk(section_title=section.title, lines=chunk_lines))

    return chunks
