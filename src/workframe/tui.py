from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.widgets import Input, Static
from rich.text import Text

from workframe.tui_skins import render_tui_skin
from workframe.tui_state import TuiReaderState


BAR_TEXT_LIMIT = 72


class ReaderScroll(VerticalScroll):
    can_focus = True

    BINDINGS = [
        Binding("up", "reader_up", "Up", priority=True),
        Binding("down", "reader_down", "Down", priority=True),
        Binding("left", "reader_left", "Left", priority=True),
        Binding("right", "reader_right", "Right", priority=True),
        Binding("enter", "reader_accept", "Accept", priority=True),
        Binding("escape", "reader_close", "Close", priority=True),
    ]

    def action_reader_up(self) -> None:
        if not self.app._handle_search_results_key("up"):
            self.app.action_previous_match_or_page()

    def action_reader_down(self) -> None:
        if not self.app._handle_search_results_key("down"):
            self.app.action_next_match_or_page()

    def action_reader_left(self) -> None:
        if not self.app._handle_search_results_key("left"):
            self.app.action_previous_page()

    def action_reader_right(self) -> None:
        if not self.app._handle_search_results_key("right"):
            self.app.action_next_page()

    def action_reader_accept(self) -> None:
        if not self.app._handle_search_results_key("enter"):
            self.app.action_accept()

    def action_reader_close(self) -> None:
        if not self.app._handle_search_results_key("escape"):
            self.app.action_close_panel()


class WorkframeTuiApp(App):
    CSS = """
    Screen {
        layout: vertical;
        background: #0b0f14;
        color: #d9e2ec;
    }

    #top-status {
        height: 1;
        background: #16202a;
        color: #d6f3ff;
        text-style: bold;
        padding: 0 1;
    }

    #reader-scroll {
        height: 1fr;
        background: #0b0f14;
        padding: 0 1;
    }

    #reader-body {
        width: 100%;
        color: #d9e2ec;
        padding-bottom: 2;
    }

    #command-bar {
        height: 1;
        background: #121922;
        color: #8bd5ca;
        padding: 0 1;
    }

    #search-input {
        height: 3;
        background: #121922;
        color: #d9e2ec;
        padding: 0 1;
        display: none;
    }
    """

    BINDINGS = [
        ("n", "next_page", "Next"),
        ("j", "next_page", "Next"),
        Binding("right", "next_page", "Next", priority=True),
        Binding("down", "next_match_or_page", "Next", priority=True),
        ("enter", "accept", "Accept"),
        ("pagedown", "next_page", "Next"),
        ("p", "previous_page", "Previous"),
        ("k", "previous_page", "Previous"),
        Binding("left", "previous_page", "Previous", priority=True),
        Binding("up", "previous_match_or_page", "Previous", priority=True),
        ("pageup", "previous_page", "Previous"),
        ("s", "cycle_skin", "Skin"),
        ("b", "toggle_bookmark", "Bookmark"),
        ("m", "next_bookmark", "Next bookmark"),
        ("r", "toggle_search_results", "Results"),
        (">", "next_match", "Next match"),
        ("<", "previous_match", "Previous match"),
        ("c", "clear_search", "Clear search"),
        ("/", "start_search", "Search"),
        ("escape", "close_panel", "Close"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self, state: TuiReaderState):
        super().__init__()
        self.state = state
        self._scroll_focus_generation = 0

    def compose(self) -> ComposeResult:
        yield Static("", id="top-status", markup=False)
        with ReaderScroll(id="reader-scroll"):
            yield Static("", id="reader-body", markup=False)
        yield Static("", id="command-bar", markup=False)
        yield Input(placeholder="search term", id="search-input")

    def on_mount(self) -> None:
        self._refresh_screen()
        self._focus_reader()

    def on_key(self, event) -> None:
        if self._handle_search_results_key(getattr(event, "key", "")):
            stop = getattr(event, "stop", None)
            prevent_default = getattr(event, "prevent_default", None)
            if callable(prevent_default):
                prevent_default()
            if callable(stop):
                stop()

    def action_next_page(self) -> None:
        if self.state.show_search_results:
            self.state.move_search_result_page(1)
        else:
            self.state.next_page()
        self._refresh_screen()

    def action_accept(self) -> None:
        if self.state.show_search_results:
            self.state.jump_selected_search_result()
        else:
            self.state.next_page()
        self._refresh_screen()

    def action_previous_page(self) -> None:
        if self.state.show_search_results:
            self.state.move_search_result_page(-1)
        else:
            self.state.previous_page()
        self._refresh_screen()

    def action_next_match_or_page(self) -> None:
        if self.state.show_search_results:
            self.state.move_search_result_cursor(1)
            self._refresh_screen()
        elif self.state.search_matches:
            self.state.next_match()
            self._refresh_screen()
        else:
            self._scroll_reader_by(3)

    def action_previous_match_or_page(self) -> None:
        if self.state.show_search_results:
            self.state.move_search_result_cursor(-1)
            self._refresh_screen()
        elif self.state.search_matches:
            self.state.previous_match()
            self._refresh_screen()
        else:
            self._scroll_reader_by(-3)

    def action_cycle_skin(self) -> None:
        self.state.cycle_skin()
        self._refresh_screen()

    def action_toggle_bookmark(self) -> None:
        self.state.toggle_bookmark()
        self._refresh_screen()

    def action_next_bookmark(self) -> None:
        self.state.jump_next_bookmark()
        self._refresh_screen()

    def action_next_match(self) -> None:
        if self.state.show_search_results:
            self.state.move_search_result_cursor(1)
            self._refresh_screen()
            return
        self.state.next_match()
        self._refresh_screen()

    def action_previous_match(self) -> None:
        if self.state.show_search_results:
            self.state.move_search_result_cursor(-1)
            self._refresh_screen()
            return
        self.state.previous_match()
        self._refresh_screen()

    def action_toggle_search_results(self) -> None:
        self.state.toggle_search_results_panel()
        self._refresh_screen()
        self._focus_reader()

    def action_close_panel(self) -> None:
        self.state.close_panel()
        self._refresh_screen()
        self._focus_reader()

    def action_clear_search(self) -> None:
        self.state.clear_search()
        self._refresh_screen()
        self._focus_reader()

    def action_start_search(self) -> None:
        search_input = self.query_one("#search-input", Input)
        search_input.value = ""
        self.query_one("#command-bar", Static).display = False
        search_input.display = True
        search_input.focus()

    def action_quit(self) -> None:
        self.exit(self.state.build_state())

    def on_input_submitted(self, event) -> None:
        if event.input.id != "search-input":
            return
        self.state.search(event.value)
        event.input.value = ""
        event.input.display = False
        self.query_one("#command-bar", Static).display = True
        self._refresh_screen()
        self._focus_reader()

    def _refresh_screen(self) -> None:
        self.query_one("#top-status", Static).update(self._header_text())
        self.query_one("#reader-body", Static).update(self._reader_renderable())
        self.query_one("#command-bar", Static).update(self._footer_text())
        self._schedule_reader_focus()

    def _handle_search_results_key(self, key: str) -> bool:
        if not self.state.show_search_results:
            return False
        normalized = str(key).lower()
        if normalized in ("down", "n", "j"):
            self.state.move_search_result_cursor(1)
            self._refresh_screen()
            return True
        if normalized in ("right", "pagedown"):
            self.state.move_search_result_page(1)
            self._refresh_screen()
            return True
        if normalized in ("up", "p", "k"):
            self.state.move_search_result_cursor(-1)
            self._refresh_screen()
            return True
        if normalized in ("left", "pageup"):
            self.state.move_search_result_page(-1)
            self._refresh_screen()
            return True
        if normalized == "enter":
            self.state.jump_selected_search_result()
            self._refresh_screen()
            return True
        if normalized == "escape":
            self.state.close_panel()
            self._refresh_screen()
            return True
        return False

    def _focus_reader(self) -> None:
        reader_scroll = self.query_one("#reader-scroll", ReaderScroll)
        focus = getattr(reader_scroll, "focus", None)
        if callable(focus):
            focus()

    def _schedule_reader_focus(self) -> None:
        self._scroll_focus_generation += 1
        generation = self._scroll_focus_generation
        self.call_after_refresh(
            lambda generation=generation: self._scroll_reader_focus(generation, 3)
        )

    def _scroll_reader_focus(self, generation=None, remaining_attempts: int = 0) -> None:
        if generation is not None and generation != self._scroll_focus_generation:
            return
        reader_scroll = self.query_one("#reader-scroll", VerticalScroll)
        if self.state.show_search_results:
            self._scroll_reader_to(self._search_results_scroll_target())
            self._retry_reader_focus(generation, remaining_attempts)
            return
        target = self._search_scroll_target()
        if target is None:
            reader_scroll.scroll_home(animate=False)
            return
        self._scroll_reader_to(target)
        if self._search_scroll_should_end():
            self._scroll_reader_end()
        self._retry_reader_focus(generation, remaining_attempts)

    def _retry_reader_focus(self, generation, remaining_attempts: int) -> None:
        if generation is None or remaining_attempts <= 0:
            return
        self.call_after_refresh(
            lambda generation=generation, remaining_attempts=remaining_attempts - 1: self._scroll_reader_focus(
                generation,
                remaining_attempts,
            )
        )

    def _scroll_reader_to(self, target: int) -> None:
        reader_scroll = self.query_one("#reader-scroll", VerticalScroll)
        scroll_to = getattr(reader_scroll, "scroll_to", None)
        if callable(scroll_to):
            try:
                scroll_to(y=target, animate=False, force=True)
            except TypeError:
                scroll_to(y=target, animate=False)
            return

    def _scroll_reader_end(self) -> None:
        reader_scroll = self.query_one("#reader-scroll", VerticalScroll)
        scroll_end = getattr(reader_scroll, "scroll_end", None)
        if callable(scroll_end):
            try:
                scroll_end(animate=False, force=True)
            except TypeError:
                scroll_end(animate=False)
            return

    def _scroll_reader_by(self, amount: int) -> None:
        reader_scroll = self.query_one("#reader-scroll", VerticalScroll)
        scroll_relative = getattr(reader_scroll, "scroll_relative", None)
        if callable(scroll_relative):
            try:
                scroll_relative(y=amount, animate=False, force=True)
            except TypeError:
                scroll_relative(y=amount, animate=False)
            return
        current_y = int(getattr(reader_scroll, "scroll_y", 0) or 0)
        self._scroll_reader_to(max(current_y + amount, 0))

    def _search_results_scroll_target(self) -> int:
        return 0

    def _search_scroll_target(self):
        match = self.state.current_search_match
        if not match or match.get("page_index") != self.state.page_index:
            return None
        rendered_line = _rendered_search_line_index(
            self.state.skin_name,
            int(match.get("line_index", 0)),
        )
        rendered_count = _rendered_page_line_count(
            self.state.skin_name,
            len(self.state.page_lines[self.state.page_index]),
        )
        if rendered_line >= max(rendered_count - 4, 0):
            return max(rendered_line + 2, 0)
        return max(rendered_line - 2, 0)

    def _search_scroll_should_end(self) -> bool:
        match = self.state.current_search_match
        if not match or match.get("page_index") != self.state.page_index:
            return False
        rendered_line = _rendered_search_line_index(
            self.state.skin_name,
            int(match.get("line_index", 0)),
        )
        rendered_count = _rendered_page_line_count(
            self.state.skin_name,
            len(self.state.page_lines[self.state.page_index]),
        )
        return rendered_line >= max(rendered_count - 4, 0)

    def _header_text(self) -> str:
        return _clip_text(
            "Workframe page={0}/{1} skin={2} marks={3} {4} file={5} st={6}".format(
                self.state.page_index + 1,
                self.state.total_pages,
                self.state.skin_name,
                self.state.bookmark_count,
                self.state.search_summary,
                _clip_text(self.state.title, 12),
                _clip_text(self.state.status_message, 12),
            ),
            BAR_TEXT_LIMIT,
        )

    def _footer_text(self) -> str:
        worker = (self.state.page_index % 8) + 1
        if self.state.show_search_results:
            selected = min(
                max(self.state.search_result_cursor + 1, 0),
                max(len(self.state.search_matches), 1),
            )
            return _clip_text(
                "repo=workframe task=reader.pipeline wf={0:02d} | "
                "res {1}/{2} set={3}/{4} pg={5} | U/D L/R".format(
                    worker,
                    selected,
                    len(self.state.search_matches),
                    self.state.search_result_page_index + 1,
                    max(self.state.total_search_result_pages, 1),
                    self.state.selected_search_result_page + 1,
                ),
                BAR_TEXT_LIMIT,
            )
        if self.state.search_matches:
            return _clip_text(
                "repo=workframe task=reader.pipeline wf={0:02d} | "
                "L/R pg | U/D hits | r c q".format(worker),
                BAR_TEXT_LIMIT,
            )
        return _clip_text(
            "repo=workframe task=reader.pipeline wf={0:02d} | "
            "L/R pg | U/D scroll | r / q".format(worker),
            BAR_TEXT_LIMIT,
        )

    def _reader_renderable(self):
        if self.state.show_search_results:
            return self._search_results_renderable()
        if self.state.no_color:
            return self.state.render_current_page()
        return render_tui_skin(
            self.state.page_lines[self.state.page_index],
            self.state.skin_name,
            search_term=self.state.search_term,
            current_match=self.state.current_search_match,
        )

    def _search_results_renderable(self):
        lines = self.state.search_result_lines()
        if self.state.no_color:
            return "\n".join(lines)

        output = Text()
        selected_line = (self.state.search_result_cursor - self.state.search_result_page_start) + 3
        current_line = (self.state.search_match_index - self.state.search_result_page_start) + 3
        for index, line in enumerate(lines):
            style = "white"
            if index == 0:
                style = "bold cyan"
            elif index == 1:
                style = "dim bright_black"
            elif index == selected_line:
                style = "bold reverse underline"
            elif self.state.search_result_page_start <= self.state.search_match_index < self.state.search_result_page_end and index == current_line:
                style = "bold white on #304050"
            elif line.startswith("Up/Down"):
                style = "dim bright_black"
            output.append(line, style=style)
            if index < len(lines) - 1:
                output.append("\n")
        return output


def _clip_text(value: str, limit: int) -> str:
    text = str(value)
    if len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    return text[: limit - 1] + "."


def _rendered_search_line_index(skin_name: str, raw_line_index: int) -> int:
    if skin_name == "inspect":
        return raw_line_index + 4
    if skin_name == "review":
        if raw_line_index <= 0:
            return 3
        return raw_line_index + 4
    return raw_line_index


def _rendered_page_line_count(skin_name: str, raw_line_count: int) -> int:
    search_buffer_lines = 2
    if skin_name == "inspect":
        return raw_line_count + 5 + search_buffer_lines
    if skin_name == "review":
        if raw_line_count <= 0:
            return 5 + search_buffer_lines
        return raw_line_count + 4 + search_buffer_lines
    return raw_line_count + search_buffer_lines
