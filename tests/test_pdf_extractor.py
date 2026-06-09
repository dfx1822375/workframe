from workframe.extractors.pdf import _normalize_pdf_text


def test_normalize_pdf_text_preserves_paragraph_breaks():
    raw = "alpha   beta\nline two\n\n\ngamma"
    normalized = _normalize_pdf_text(raw)

    assert normalized == "alpha beta\nline two\n\ngamma"
