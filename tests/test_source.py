from pathlib import Path

from workframe.source import detect_format


def test_detect_format_uses_suffix():
    assert detect_format(Path("book.txt")) == "txt"
    assert detect_format(Path("book.epub")) == "epub"
    assert detect_format(Path("book.pdf")) == "pdf"
