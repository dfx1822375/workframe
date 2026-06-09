from pathlib import Path

import workframe.entry as entry
from workframe.entry import (
    build_output,
    build_parser,
    build_tui_state,
    main,
    persist_tui_state,
)
from workframe.session import build_document_key, save_session, set_document_session


def test_build_parser_accepts_file_argument():
    parser = build_parser()
    args = parser.parse_args([str(Path("sample.txt"))])
    assert args.path == Path("sample.txt")


def test_build_parser_allows_missing_file_argument():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.path is None


def test_build_parser_defaults_to_wide_tui_viewport():
    parser = build_parser()
    args = parser.parse_args([])

    assert args.width == 120
    assert args.height == 28


def test_build_parser_accepts_self_check_flag():
    parser = build_parser()
    args = parser.parse_args(["--self-check"])

    assert args.self_check is True


def test_run_self_check_reports_runtime_capabilities():
    report = entry.run_self_check()

    assert "workframe self-check" in report
    assert "python=" in report
    assert "textual=" in report
    assert "formats=.epub,.pdf,.txt" in report
    assert "recent-store=" in report


def test_main_self_check_prints_report(capsys):
    exit_code = main(["--self-check"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "workframe self-check" in captured.out
    assert "formats=.epub,.pdf,.txt" in captured.out


def test_build_output_renders_txt_file(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("alpha\n\nbeta", encoding="utf-8")

    output = build_output(path, width=20, height=10)

    assert "alpha" in output


def test_main_returns_nonzero_for_missing_file():
    exit_code = main(["missing-file.txt"])
    assert exit_code == 1


def test_main_reports_input_error_for_unsupported_file(tmp_path, capsys):
    path = tmp_path / "notes.md"
    path.write_text("alpha", encoding="utf-8")

    exit_code = main([str(path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Workframe input error:" in captured.out
    assert "Unsupported file type:" in captured.out


def test_build_tui_state_restores_saved_page_and_skin(tmp_path):
    path = tmp_path / "book.txt"
    path.write_text("alpha\n\nbeta\n\ngamma", encoding="utf-8")
    session_path = tmp_path / ".workframe-session.json"
    document_key = build_document_key(path)
    save_session(
        session_path,
        set_document_session(
            {},
            document_key,
            {
                "page_index": 1,
                "skin_name": "review",
                "bookmarks": [0],
                "search_term": "needle",
            },
        ),
    )

    state = build_tui_state(
        path,
        width=20,
        height=12,
        no_color=True,
        skin="inspect",
    )

    assert state.page_index == 1
    assert state.skin_name == "review"
    assert state.title == "book"
    assert state.bookmarks == [0]
    assert state.search_term == "needle"


def test_persist_tui_state_writes_page_and_skin_without_losing_saved_fields(tmp_path):
    path = tmp_path / "book.txt"
    path.write_text("alpha\n\nbeta\n\ngamma", encoding="utf-8")
    session_path = tmp_path / ".workframe-session.json"
    document_key = build_document_key(path)
    save_session(
        session_path,
        set_document_session(
            {},
            document_key,
            {
                "page_index": 0,
                "skin_name": "inspect",
                "bookmarks": [0],
                "search_term": "needle",
            },
        ),
    )
    state = build_tui_state(
        path,
        width=20,
        height=12,
        no_color=True,
        skin="inspect",
    )
    state.next_page()
    state.cycle_skin()

    persist_tui_state(state)

    restored = build_tui_state(
        path,
        width=20,
        height=12,
        no_color=True,
        skin="inspect",
    )
    assert restored.page_index == 1
    assert restored.skin_name == "pipeline"
    assert restored.bookmarks == [0]
    assert restored.search_term == "needle"


def test_main_interactive_routes_through_tui_state_without_launching_textual(
    tmp_path, monkeypatch
):
    path = tmp_path / "book.txt"
    path.write_text("alpha\n\nbeta\n\ngamma", encoding="utf-8")
    called_states = []
    recent_paths = []

    def fake_run_tui_state(state):
        called_states.append(state)
        state.next_page()
        state.cycle_skin()

    monkeypatch.setattr(entry, "run_tui_state", fake_run_tui_state)
    monkeypatch.setattr(entry, "update_recent_file", recent_paths.append)

    exit_code = main(
        [
            str(path),
            "--interactive",
            "--width",
            "20",
            "--height",
            "12",
            "--no-color",
        ]
    )

    assert exit_code == 0
    assert len(called_states) == 1
    assert called_states[0].title == "book"
    assert recent_paths == [path]


def test_main_interactive_uses_configured_viewport_for_pagination(
    tmp_path, monkeypatch
):
    path = tmp_path / "book.txt"
    path.write_text("alpha\n\nbeta", encoding="utf-8")
    build_calls = []

    def fake_configure_console_viewport(width, height):
        assert (width, height) == (120, 28)
        return (100, 28)

    def fake_build_tui_state(path_arg, width, height, no_color=False, skin="inspect"):
        build_calls.append((path_arg, width, height, no_color, skin))
        return entry.TuiReaderState(
            page_lines=[["alpha"]],
            title="book",
            no_color=no_color,
            skin_name=skin,
        )

    monkeypatch.setattr(entry, "configure_console_viewport", fake_configure_console_viewport)
    monkeypatch.setattr(entry, "build_tui_state", fake_build_tui_state)
    monkeypatch.setattr(entry, "run_tui_state", lambda state: None)
    monkeypatch.setattr(entry, "persist_tui_state", lambda state: None)
    monkeypatch.setattr(entry, "update_recent_file", lambda path_arg: None)

    exit_code = main([str(path), "--interactive"])

    assert exit_code == 0
    assert build_calls == [(path, 100, 28, False, "inspect")]


def test_main_without_path_routes_through_tui_startup_page(
    tmp_path, monkeypatch
):
    path = tmp_path / "book.txt"
    path.write_text("alpha\n\nbeta", encoding="utf-8")
    calls = []

    def fake_configure_console_viewport(width, height):
        calls.append(("viewport", width, height))
        return (100, 28)

    def fake_choose_start_file_interactive():
        calls.append(("startup",))
        return path

    def fake_build_tui_state(path_arg, width, height, no_color=False, skin="inspect"):
        calls.append(("build", path_arg, width, height))
        return entry.TuiReaderState(
            page_lines=[["alpha"]],
            title="book",
            no_color=no_color,
            skin_name=skin,
        )

    monkeypatch.setattr(entry, "configure_console_viewport", fake_configure_console_viewport)
    monkeypatch.setattr(entry, "choose_start_file_interactive", fake_choose_start_file_interactive)
    monkeypatch.setattr(entry, "build_tui_state", fake_build_tui_state)
    monkeypatch.setattr(entry, "run_tui_state", lambda state: None)
    monkeypatch.setattr(entry, "persist_tui_state", lambda state: None)
    monkeypatch.setattr(entry, "update_recent_file", lambda path_arg: None)

    exit_code = main([])

    assert exit_code == 0
    assert calls == [
        ("viewport", 120, 28),
        ("startup",),
        ("build", path, 100, 28),
    ]


def test_choose_start_file_interactive_falls_back_to_console_menu(monkeypatch, tmp_path):
    path = tmp_path / "book.txt"
    path.write_text("alpha", encoding="utf-8")

    def missing_textual_startup():
        raise RuntimeError("Textual TUI dependencies are not installed.")

    monkeypatch.setattr(entry, "run_startup_tui", missing_textual_startup)
    monkeypatch.setattr(entry, "choose_start_file", lambda: path)

    assert entry.choose_start_file_interactive() == path
