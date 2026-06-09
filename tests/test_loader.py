from workframe.loader import load_document


def test_load_document_supports_txt(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("alpha\n\nbeta", encoding="utf-8")

    document = load_document(path)

    assert document.title == "notes"
    assert document.source_format == "txt"
