from workframe.extractors.txt import extract_txt


def test_extract_txt_creates_single_section(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("alpha\n\nbeta", encoding="utf-8")

    document = extract_txt(path)

    assert document.source_format == "txt"
    assert document.sections[0].paragraphs == ["alpha", "beta"]
