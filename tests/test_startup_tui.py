from pathlib import Path

from workframe.startup_tui import StartupChoiceState, build_recent_items


def test_build_recent_items_filters_missing_paths(tmp_path, monkeypatch):
    existing = tmp_path / "book.txt"
    missing = tmp_path / "missing.txt"
    existing.write_text("alpha", encoding="utf-8")
    saved = []

    monkeypatch.setattr(
        "workframe.startup_tui.load_recent_files",
        lambda: [str(missing), str(existing)],
    )
    monkeypatch.setattr("workframe.startup_tui.save_recent_files", saved.append)

    assert build_recent_items() == [existing]
    assert saved == [[str(existing)]]


def test_startup_choice_accepts_selected_recent_file(tmp_path):
    recent = tmp_path / "book.txt"
    recent.write_text("alpha", encoding="utf-8")
    state = StartupChoiceState([recent])

    assert state.accept_recent() == recent
    assert state.error_message == ""


def test_startup_choice_rejects_empty_recent_list():
    state = StartupChoiceState([])

    assert state.accept_recent() is None
    assert "empty" in state.error_message


def test_startup_choice_accepts_quoted_manual_path(tmp_path):
    path = tmp_path / "book.txt"
    path.write_text("alpha", encoding="utf-8")
    state = StartupChoiceState([])

    assert state.accept_manual_path('"{0}"'.format(path)) == path
    assert state.error_message == ""


def test_startup_choice_reports_invalid_manual_path(tmp_path):
    path = tmp_path / "missing.txt"
    state = StartupChoiceState([])

    assert state.accept_manual_path(str(path)) is None
    assert "status=path-missing" in state.error_message
    assert "action=check-path" in state.error_message


def test_startup_choice_reports_unsupported_manual_path_with_supported_types(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("alpha", encoding="utf-8")
    state = StartupChoiceState([])

    assert state.accept_manual_path(str(path)) is None
    assert "status=unsupported-type" in state.error_message
    assert ".txt" in state.error_message
    assert ".pdf" in state.error_message
    assert ".epub" in state.error_message
    assert "action=paste-supported-file" in state.error_message


def test_startup_choice_accepts_recent_when_manual_input_is_empty(tmp_path):
    recent = tmp_path / "book.txt"
    recent.write_text("alpha", encoding="utf-8")
    state = StartupChoiceState([recent])

    assert state.accept_manual_or_recent("") == recent


def test_startup_choice_accepts_first_file_from_multi_file_drop(tmp_path):
    first = tmp_path / "first book.txt"
    second = tmp_path / "second book.txt"
    first.write_text("alpha", encoding="utf-8")
    second.write_text("beta", encoding="utf-8")
    state = StartupChoiceState([])

    assert state.accept_manual_path('"{0}" "{1}"'.format(first, second)) == first


def test_startup_choice_shortens_error_for_footer(tmp_path):
    missing = tmp_path / "missing-book-with-a-very-long-name-that-should-not-break-the-footer.txt"
    state = StartupChoiceState([])

    assert state.accept_manual_path(str(missing)) is None
    assert len(state.footer_message()) <= 78
    assert "status=path-missing" in state.footer_message()


def test_startup_recent_text_uses_compact_paths(tmp_path):
    recent = tmp_path / "nested" / "book.txt"
    recent.parent.mkdir()
    recent.write_text("alpha", encoding="utf-8")
    state = StartupChoiceState([recent])

    text = state.recent_text()

    assert "book.txt" in text
    assert "task=artifact.scan" in text
    assert str(recent) not in text
