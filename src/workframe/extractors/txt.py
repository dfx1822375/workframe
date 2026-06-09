from pathlib import Path

from workframe.model import Document, Section


def extract_txt(path: Path) -> Document:
    content = path.read_text(encoding="utf-8")
    paragraphs = [item.strip() for item in content.split("\n\n") if item.strip()]
    return Document(
        title=path.stem,
        source_format="txt",
        sections=[Section(title=path.stem, paragraphs=paragraphs)],
    )
