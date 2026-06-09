from workframe.recent import _clean_input_path, _print_start_menu, choose_start_file


def test_print_start_menu_shows_options(capsys):
    _print_start_menu([])

    output = capsys.readouterr().out
    assert "Workframe Start Menu" in output
    assert "[1] Recent files" in output
    assert "[2] Enter file path" in output
    assert "[3] Exit" in output


def test_choose_start_file_reprompts_after_missing_manual_path(tmp_path, monkeypatch, capsys):
    valid = tmp_path / "book.txt"
    valid.write_text("alpha", encoding="utf-8")
    missing = tmp_path / "missing.txt"
    answers = iter(["2", str(missing), "2", str(valid)])

    monkeypatch.setattr("workframe.recent.load_recent_files", lambda: [])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))

    assert choose_start_file() == valid
    assert "File not found" in capsys.readouterr().out


def test_choose_start_file_reprompts_after_unsupported_manual_path(tmp_path, monkeypatch, capsys):
    invalid = tmp_path / "book"
    valid = tmp_path / "book.txt"
    invalid.write_text("alpha", encoding="utf-8")
    valid.write_text("alpha", encoding="utf-8")
    answers = iter(["2", str(invalid), "2", str(valid)])

    monkeypatch.setattr("workframe.recent.load_recent_files", lambda: [])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))

    assert choose_start_file() == valid
    output = capsys.readouterr().out
    assert "Unsupported file type: <none>" in output
    assert ".txt" in output


def test_clean_input_path_accepts_quoted_dragged_path(tmp_path):
    path = tmp_path / "book with space.txt"

    assert _clean_input_path('  "{0}"  '.format(path)) == path


def test_clean_input_path_uses_first_file_when_multiple_paths_are_dropped(tmp_path):
    first = tmp_path / "first book.txt"
    second = tmp_path / "second book.txt"

    assert _clean_input_path('"{0}" "{1}"'.format(first, second)) == first


def test_clean_input_path_accepts_file_uri(tmp_path):
    path = tmp_path / "book.txt"

    assert _clean_input_path(path.as_uri()) == path
