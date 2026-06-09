from pathlib import Path
from typing import List, Optional

from workframe.recent import (
    _clean_input_path,
    _validate_start_file,
    load_recent_files,
    save_recent_files,
)

try:
    from textual.app import App
    from textual.widgets import Input, Static
except ModuleNotFoundError:
    App = object
    Input = None
    Static = None


def build_recent_items() -> List[Path]:
    raw_items = load_recent_files()
    items = [Path(item) for item in raw_items]
    existing = [item for item in items if item.exists()]
    cleaned = [str(item) for item in existing]
    if cleaned != raw_items:
        try:
            save_recent_files(cleaned)
        except Exception:
            pass
    return existing


class StartupChoiceState(object):
    def __init__(self, recent_items: List[Path]):
        self.recent_items = list(recent_items)
        self.selected_index = 0
        self.error_message = ""

    def move_up(self) -> None:
        if not self.recent_items:
            return
        self.selected_index = (self.selected_index - 1) % len(self.recent_items)

    def move_down(self) -> None:
        if not self.recent_items:
            return
        self.selected_index = (self.selected_index + 1) % len(self.recent_items)

    def accept_recent(self) -> Optional[Path]:
        if not self.recent_items:
            self.error_message = "Recent file list is empty."
            return None
        self.error_message = ""
        return self.recent_items[self.selected_index]

    def accept_manual_path(self, raw: str) -> Optional[Path]:
        if not raw.strip():
            self.error_message = "status=empty-path action=paste-supported-file"
            return None
        path = _clean_input_path(raw)
        message = _validate_start_file(path)
        if message:
            self.error_message = _status_error(message)
            return None
        self.error_message = ""
        return path

    def accept_manual_or_recent(self, raw: str) -> Optional[Path]:
        if not raw.strip():
            return self.accept_recent()
        return self.accept_manual_path(raw)

    def footer_message(self) -> str:
        if self.error_message:
            return _clip_text(self.error_message, 78)
        return "Up/Down select | Enter open recent | paste path then Enter | Esc quit"

    def recent_text(self) -> str:
        if not self.recent_items:
            return "Recent file list is empty.\n\nType or drag a file path below."

        lines = ["Recent artifacts task=artifact.scan:"]
        for index, item in enumerate(self.recent_items[:10]):
            marker = ">" if index == self.selected_index else " "
            lines.append("{0} {1:02d}  {2}".format(marker, index + 1, _compact_path(item)))
        return "\n".join(lines)


class StartupTuiApp(App):
    CSS = """
    Screen {
        layout: vertical;
        background: #0b0f14;
        color: #d9e2ec;
    }

    #startup-header {
        height: 1;
        background: #16202a;
        color: #d6f3ff;
        text-style: bold;
        padding: 0 1;
    }

    #startup-list {
        height: 1fr;
        background: #0b0f14;
        padding: 1 1;
    }

    #manual-path {
        height: 3;
        background: #121922;
        color: #d9e2ec;
        padding: 0 1;
    }

    #startup-footer {
        height: 1;
        background: #121922;
        color: #8bd5ca;
        padding: 0 1;
    }
    """

    BINDINGS = [
        ("up", "cursor_up", "Up"),
        ("down", "cursor_down", "Down"),
        ("enter", "accept_recent", "Open"),
        ("escape", "quit", "Quit"),
    ]

    def __init__(self, state: StartupChoiceState):
        super().__init__()
        self.state = state

    def compose(self):
        if Static is None or Input is None:
            raise RuntimeError(
                'Textual TUI dependencies are not installed. Run: python -m pip install -e ".[dev]"'
            )
        yield Static(self._header_text(), id="startup-header", markup=False)
        yield Static("", id="startup-list", markup=False)
        yield Input(placeholder="Enter or drag a txt/pdf/epub path, then press Enter", id="manual-path")
        yield Static("", id="startup-footer", markup=False)

    def on_mount(self) -> None:
        self._refresh_screen()
        self.query_one("#manual-path").focus()

    def action_cursor_up(self) -> None:
        self.state.move_up()
        self._refresh_screen()

    def action_cursor_down(self) -> None:
        self.state.move_down()
        self._refresh_screen()

    def action_accept_recent(self) -> None:
        path = self.state.accept_recent()
        if path is None:
            self._refresh_screen()
            return
        self.exit(path)

    def action_quit(self) -> None:
        self.exit(None)

    def on_input_submitted(self, event) -> None:
        path = self.state.accept_manual_or_recent(event.value)
        if path is None:
            self._refresh_screen()
            event.input.value = ""
            return
        self.exit(path)

    def _refresh_screen(self) -> None:
        self.query_one("#startup-header").update(self._header_text())
        self.query_one("#startup-list").update(self._recent_text())
        self.query_one("#startup-footer").update(self._footer_text())

    def _header_text(self) -> str:
        return "Workframe startup task=reader.pipeline status=select-file"

    def _recent_text(self) -> str:
        return self.state.recent_text()

    def _footer_text(self) -> str:
        return self.state.footer_message()


def run_startup_tui(recent_items: Optional[List[Path]] = None) -> Optional[Path]:
    if App is object:
        raise RuntimeError(
            'Textual TUI dependencies are not installed. Run: python -m pip install -e ".[dev]"'
        )
    state = StartupChoiceState(recent_items if recent_items is not None else build_recent_items())
    app = StartupTuiApp(state)
    return app.run()


def _clip_text(value: str, limit: int) -> str:
    text = str(value)
    if len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    return text[: limit - 1] + "."


def _compact_path(path: Path) -> str:
    parent = path.parent.name
    if parent:
        return _clip_text("{0}/{1}".format(parent, path.name), 72)
    return _clip_text(path.name, 72)


def _status_error(message: str) -> str:
    if message.startswith("File not found:"):
        return "status=path-missing detail={0} action=check-path".format(
            message.split(":", 1)[1].strip()
        )
    if message.startswith("Path is not a file:"):
        return "status=not-file detail={0} action=paste-file-path".format(
            message.split(":", 1)[1].strip()
        )
    if message.startswith("Unsupported file type:"):
        return "status=unsupported-type detail={0} action=paste-supported-file".format(
            message.split(":", 1)[1].strip()
        )
    return "status=input-error detail={0} action=retry".format(message)
