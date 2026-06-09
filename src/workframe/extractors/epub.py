from pathlib import Path

from workframe.model import Document, Section


def extract_epub(path: Path) -> Document:
    try:
        from bs4 import BeautifulSoup
        from ebooklib import ITEM_DOCUMENT, epub
    except ImportError as exc:
        raise RuntimeError(
            "缺少 EPUB 解析依赖，请先安装 beautifulsoup4、EbookLib、lxml"
        ) from exc

    book = epub.read_epub(str(path))
    sections = []

    for index, item in enumerate(book.get_items_of_type(ITEM_DOCUMENT), start=1):
        html = item.get_body_content().decode("utf-8", errors="ignore")
        title, paragraphs = _extract_epub_html(BeautifulSoup(html, "lxml"), index)
        if paragraphs:
            sections.append(Section(title=title, paragraphs=paragraphs))

    if not sections:
        sections = [Section(title=path.stem, paragraphs=["(empty epub)"])]

    title = getattr(book, "title", None) or path.stem
    return Document(title=title, source_format="epub", sections=sections)


def _extract_epub_html(soup, index: int):
    heading = soup.find(["h1", "h2", "h3", "title"])
    title = heading.get_text(" ", strip=True) if heading else "chapter_{0}".format(index)

    paragraphs = []
    for node in soup.find_all(["p", "li", "blockquote"]):
        text = node.get_text(" ", strip=True)
        text = _normalize_text(text)
        if text:
            paragraphs.append(text)

    if not paragraphs:
        body_text = _normalize_text(soup.get_text(" ", strip=True))
        if body_text:
            paragraphs.append(body_text)

    return title, paragraphs


def _normalize_text(text: str) -> str:
    return " ".join(text.split()).strip()
