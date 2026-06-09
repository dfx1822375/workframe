import os
import sys
from argparse import ArgumentParser
from importlib.util import find_spec
from pathlib import Path
from typing import Optional, Sequence

from workframe.console import configure_console_viewport, prepare_console
from workframe.loader import load_document
from workframe.paginate import paginate_document_chunks
from workframe.recent import choose_start_file, recent_store_path, update_recent_file
from workframe.session import (
    build_document_key,
    get_document_session,
    load_session,
    save_session,
    set_document_session,
)
from workframe.shell import SimpleSession, content_height_for_terminal
from workframe.skins import render_skin
from workframe.startup_tui import run_startup_tui
from workframe.source import SUPPORTED_FORMATS
from workframe.tui_state import TuiReaderState


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(prog="wfrm")
    parser.add_argument("path", nargs="?", type=Path)
    parser.add_argument("--width", type=int, default=120)
    parser.add_argument("--height", type=int, default=28)
    parser.add_argument("--interactive", action="store_true")
    parser.add_argument("--no-color", action="store_true")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument(
        "--skin",
        choices=["inspect", "pipeline", "review"],
        default="inspect",
    )
    return parser


def run_self_check() -> str:
    package_specs = {
        "textual": "textual",
        "pymupdf": "fitz",
        "ebooklib": "ebooklib",
        "beautifulsoup4": "bs4",
        "lxml": "lxml",
    }
    lines = [
        "workframe self-check",
        "python={0}".format(sys.version.split()[0]),
        "executable={0}".format(sys.executable),
        "formats={0}".format(
            ",".join(".{0}".format(item) for item in sorted(SUPPORTED_FORMATS))
        ),
        "recent-store={0}".format(recent_store_path()),
    ]
    for label, module_name in package_specs.items():
        lines.append("{0}={1}".format(label, "ok" if find_spec(module_name) else "missing"))
    return "\n".join(lines)


def build_output(
    path: Path,
    width: int,
    height: int,
    no_color: bool = False,
    skin: str = "inspect",
) -> str:
    document = load_document(path)
    chunks = paginate_document_chunks(
        document,
        width=width,
        height=content_height_for_terminal(height),
    )
    if not chunks:
        return ""
    rendered = render_skin(chunks[0].lines, skin)
    if no_color:
        rendered = [_strip_ansi(line) for line in rendered]
    return "\n".join(rendered)


def build_session(
    path: Path,
    width: int,
    height: int,
    no_color: bool = False,
    skin: str = "inspect",
) -> SimpleSession:
    document = load_document(path)
    chunks = paginate_document_chunks(
        document,
        width=width,
        height=content_height_for_terminal(height),
    )
    pages = [chunk.lines for chunk in chunks]
    section_titles = [chunk.section_title for chunk in chunks]

    session_store_path = path.parent / ".workframe-session.json"
    session_payload = load_session(session_store_path)
    document_key = build_document_key(path)
    saved = get_document_session(session_payload, document_key)

    saved_skin = saved.get("skin_name", skin)
    saved_page = saved.get("page_index", 0)
    saved_bookmarks = set(saved.get("bookmarks", []))
    session = SimpleSession(
        page_lines=pages or [["(empty document)"]],
        title=document.title,
        skin_name=saved_skin,
        no_color=no_color,
        page_index=saved_page,
        bookmarks=saved_bookmarks,
        search_term="",
        section_titles=section_titles or [document.title],
    )
    session.status_message = "session restored"
    session._session_store_path = session_store_path
    session._document_key = document_key
    session._session_payload = session_payload
    return session


def build_tui_state(
    path: Path,
    width: int,
    height: int,
    no_color: bool = False,
    skin: str = "inspect",
) -> TuiReaderState:
    document = load_document(path)
    chunks = paginate_document_chunks(
        document,
        width=width,
        height=content_height_for_terminal(height),
    )
    pages = [chunk.lines for chunk in chunks]
    section_titles = [chunk.section_title for chunk in chunks]

    session_store_path = path.parent / ".workframe-session.json"
    session_payload = load_session(session_store_path)
    document_key = build_document_key(path)
    saved = get_document_session(session_payload, document_key)

    saved_skin = saved.get("skin_name", skin)
    saved_page = saved.get("page_index", 0)
    state = TuiReaderState(
        page_lines=pages or [["(empty document)"]],
        title=document.title,
        skin_name=saved_skin,
        no_color=no_color,
        page_index=saved_page,
        section_titles=section_titles or [document.title],
        bookmarks=saved.get("bookmarks", []),
        search_term=saved.get("search_term", ""),
    )
    state.status_message = "session restored"
    state._session_store_path = session_store_path
    state._document_key = document_key
    state._session_payload = session_payload
    return state


def persist_session(session: SimpleSession) -> None:
    store_path = getattr(session, "_session_store_path", None)
    document_key = getattr(session, "_document_key", None)
    session_payload = getattr(session, "_session_payload", None)

    if store_path is None or document_key is None or session_payload is None:
        return

    updated_payload = set_document_session(
        session_payload,
        document_key,
        session.build_state(),
    )
    save_session(store_path, updated_payload)


def persist_tui_state(state: TuiReaderState) -> None:
    store_path = getattr(state, "_session_store_path", None)
    document_key = getattr(state, "_document_key", None)
    session_payload = getattr(state, "_session_payload", None)

    if store_path is None or document_key is None or session_payload is None:
        return

    updated_payload = set_document_session(
        session_payload,
        document_key,
        state.build_state(),
    )
    save_session(store_path, updated_payload)


def run_tui_state(state: TuiReaderState) -> None:
    try:
        from workframe.tui import WorkframeTuiApp
    except ModuleNotFoundError as exc:
        if exc.name != "textual":
            raise
        raise RuntimeError(
            'Textual TUI dependencies are not installed. Run: python -m pip install -e ".[dev]"'
        ) from exc

    app = WorkframeTuiApp(state)
    app.run()


def choose_start_file_interactive() -> Path:
    try:
        selected = run_startup_tui()
    except RuntimeError as exc:
        if "Textual TUI dependencies" not in str(exc):
            raise
        return choose_start_file()

    if selected is None:
        raise RuntimeError("Startup canceled by user.")
    return selected


def main(argv: Optional[Sequence[str]] = None) -> int:
    prepare_console()
    try:
        parser = build_parser()
        args = parser.parse_args(argv)
        if args.self_check:
            print(run_self_check())
            return 0
        should_run_interactive = args.interactive or _should_default_interactive(args.path)
        target_path = args.path
        if should_run_interactive:
            viewport_width, viewport_height = configure_console_viewport(args.width, args.height)
            if target_path is None:
                target_path = choose_start_file_interactive()
            state = build_tui_state(
                target_path,
                width=viewport_width,
                height=viewport_height,
                no_color=args.no_color,
                skin=args.skin,
            )
            try:
                run_tui_state(state)
            finally:
                persist_tui_state(state)
            update_recent_file(target_path)
            return 0

        if target_path is None:
            target_path = choose_start_file()
        output = build_output(
            target_path,
            width=args.width,
            height=args.height,
            no_color=args.no_color,
            skin=args.skin,
        )
        print(output)
        update_recent_file(target_path)
        return 0
    except RuntimeError as exc:
        print("Workframe startup failed: {0}".format(exc))
        _pause_before_exit()
        return 1
    except FileNotFoundError as exc:
        print("File not found: {0}".format(exc))
        _pause_before_exit()
        return 1
    except ValueError as exc:
        print("Workframe input error: {0}".format(exc))
        _pause_before_exit()
        return 1
    except Exception as exc:
        print("Workframe unexpected error: {0}".format(exc))
        _pause_before_exit()
        return 1


def _strip_ansi(text: str) -> str:
    cleaned = text
    while "\033[" in cleaned:
        start = cleaned.find("\033[")
        end = cleaned.find("m", start)
        if end == -1:
            break
        cleaned = cleaned[:start] + cleaned[end + 1:]
    return cleaned


def _pause_before_exit() -> None:
    if os.name != "nt":
        return
    try:
        input("Press Enter to exit...")
    except Exception:
        pass


def _should_default_interactive(path_argument) -> bool:
    if path_argument is None:
        return True
    return bool(getattr(sys, "frozen", False))


if __name__ == "__main__":
    raise SystemExit(main())
