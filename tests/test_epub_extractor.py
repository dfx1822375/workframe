from bs4 import BeautifulSoup

from workframe.extractors.epub import _extract_epub_html, _normalize_text


def test_normalize_text_collapses_whitespace():
    assert _normalize_text(" alpha   beta \n gamma ") == "alpha beta gamma"


def test_extract_epub_html_reads_heading_and_paragraphs():
    soup = BeautifulSoup(
        "<html><body><h1>第一章</h1><p>alpha</p><p>beta</p></body></html>",
        "lxml",
    )
    title, paragraphs = _extract_epub_html(soup, 1)

    assert title == "第一章"
    assert paragraphs == ["alpha", "beta"]
