from pathlib import Path

from workframe.extractors.epub import extract_epub
from workframe.extractors.pdf import extract_pdf
from workframe.extractors.txt import extract_txt
from workframe.model import Document
from workframe.source import detect_format


def load_document(path: Path) -> Document:
    source_format = detect_format(path)
    if source_format == "txt":
        return extract_txt(path)
    if source_format == "epub":
        return extract_epub(path)
    if source_format == "pdf":
        return extract_pdf(path)
    raise ValueError("不支持的文件类型：{0}".format(path.suffix or "<none>"))
