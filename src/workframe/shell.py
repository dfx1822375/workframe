import os
import re
from typing import List, Optional, Set

from workframe.skins import render_skin
from workframe.theme import (
    BG_HIGHLIGHT,
    BG_HIGHLIGHT_SOFT,
    BG_NAVY,
    BG_PANEL,
    BG_STATUS,
    BOLD,
    DIM,
    FG_AMBER,
    FG_BLACK,
    FG_CYAN,
    FG_GREEN,
    FG_PURPLE,
    FG_SLATE,
    FG_TEAL,
    FG_WHITE,
    UNDERLINE,
    paint,
)

FRAME_RESERVED_LINES = 8


class SimpleSession(object):
    def __init__(
        self,
        page_lines: List[List[str]],
        title: str,
        skin_name: str = "inspect",
        no_color: bool = False,
        page_index: int = 0,
        bookmarks: Optional[Set[int]] = None,
        search_term: str = "",
        section_titles: Optional[List[str]] = None,
    ):
        self.page_lines = page_lines
        self.title = title
        self.skin_name = skin_name
        self.no_color = no_color
        self.page_index = min(max(page_index, 0), max(len(page_lines) - 1, 0))
        self.bookmarks = set(bookmarks or set())
        self.search_term = search_term
        self.search_matches = []
        self.search_page_map = {}
        self.search_match_index = -1
        self.section_titles = section_titles or [""] * len(page_lines)
        self.status_message = "ready"
        self.show_help = False
        self.show_sections = False
        self.show_bookmarks = False
        self.show_search_results = False
        self.section_cursor = 0
        self.bookmark_cursor = 0
        self.search_result_cursor = 0
        if self.search_term:
            self._rebuild_search_matches()
        self._sync_section_cursor_with_page()
        self._sync_bookmark_cursor_with_page()
        self._sync_search_result_cursor()

    def __getattr__(self, name):
        if name == "skin_nameGG":
            return self.skin_name
        raise AttributeError("'SimpleSession' object has no attribute '{0}'".format(name))

    @property
    def total_pages(self) -> int:
        return len(self.page_lines)

    def current_page_lines(self) -> List[str]:
        if not self.page_lines:
            return ["(empty document)"]
        rendered = render_skin(self.page_lines[self.page_index], self.skin_name)
        if self.search_term:
            rendered = [self._highlight_search(line, line_index) for line_index, line in enumerate(rendered)]
        if self.no_color:
            return [_strip_ansi(line) for line in rendered]
        return rendered

    def next_page(self) -> bool:
        if self.show_sections:
            return self.move_section_cursor(1)
        if self.show_bookmarks:
            return self.move_bookmark_cursor(1)
        if self.show_search_results:
            return self.move_search_result_cursor(1)
        if self.page_index + 1 >= self.total_pages:
            self.status_message = "already at last page"
            return False
        self.page_index += 1
        self.status_message = "page advanced"
        self._sync_search_index_with_page()
        return True

    def previous_page(self) -> bool:
        if self.show_sections:
            return self.move_section_cursor(-1)
        if self.show_bookmarks:
            return self.move_bookmark_cursor(-1)
        if self.show_search_results:
            return self.move_search_result_cursor(-1)
        if self.page_index <= 0:
            self.status_message = "already at first page"
            return False
        self.page_index -= 1
        self.status_message = "page moved back"
        self._sync_search_index_with_page()
        return True

    def cycle_skin(self) -> str:
        skins = ["inspect", "pipeline", "review"]
        current_index = skins.index(self.skin_name)
        self.skin_name = skins[(current_index + 1) % len(skins)]
        self.status_message = "skin changed to {0}".format(self.skin_name)
        return self.skin_name

    def toggle_help(self) -> bool:
        if self.show_help:
            self._close_panels()
            self.status_message = "help hidden"
            return False
        self._close_panels()
        self.show_help = True
        self.status_message = "help visible"
        return True

    def toggle_sections(self) -> bool:
        if self.show_sections:
            self._close_panels()
            self.status_message = "sections hidden"
            return False
        self._close_panels()
        self._sync_section_cursor_with_page()
        self.show_sections = True
        self.status_message = "sections visible"
        return True

    def toggle_bookmark_panel(self) -> bool:
        if self.show_bookmarks:
            self._close_panels()
            self.status_message = "bookmarks hidden"
            return False
        self._close_panels()
        self._sync_bookmark_cursor_with_page()
        self.show_bookmarks = True
        self.status_message = "bookmarks visible"
        return True

    def toggle_search_results_panel(self) -> bool:
        if self.show_search_results:
            self._close_panels()
            self.status_message = "search results hidden"
            return False
        self._close_panels()
        self._sync_search_result_cursor()
        self.show_search_results = True
        self.status_message = "search results visible"
        return True

    def close_overlay(self) -> bool:
        if not self._any_overlay_open():
            self.status_message = "no panel to close"
            return False
        self._close_panels()
        self.status_message = "panel closed"
        return True

    def toggle_bookmark(self) -> bool:
        if self.page_index in self.bookmarks:
            self.bookmarks.remove(self.page_index)
            self.status_message = "bookmark removed"
            return False
        self.bookmarks.add(self.page_index)
        self.status_message = "bookmark added"
        self._sync_bookmark_cursor_with_page()
        return True

    def jump_next_bookmark(self) -> bool:
        if not self.bookmarks:
            self.status_message = "no bookmarks"
            return False
        for page in sorted(self.bookmarks):
            if page > self.page_index:
                self.page_index = page
                self.status_message = "jumped to next bookmark"
                self._sync_search_index_with_page()
                self._sync_bookmark_cursor_with_page()
                return True
        self.page_index = min(sorted(self.bookmarks)[0], max(self.total_pages - 1, 0))
        self.status_message = "wrapped to first bookmark"
        self._sync_search_index_with_page()
        self._sync_bookmark_cursor_with_page()
        return True

    def move_bookmark_cursor(self, delta: int) -> bool:
        ordered = self._ordered_bookmarks()
        if not ordered:
            self.status_message = "no bookmarks"
            return False
        self.bookmark_cursor = min(max(self.bookmark_cursor + delta, 0), len(ordered) - 1)
        self.status_message = "bookmark focus {0}/{1}".format(self.bookmark_cursor + 1, len(ordered))
        return True

    def jump_selected_bookmark(self) -> bool:
        ordered = self._ordered_bookmarks()
        if not ordered:
            self.status_message = "no bookmarks"
            return False
        self.page_index = ordered[self.bookmark_cursor]
        self.show_bookmarks = False
        self._sync_search_index_with_page()
        self._sync_bookmark_cursor_with_page()
        self.status_message = "jumped to bookmark"
        return True

    def remove_selected_bookmark(self) -> bool:
        ordered = self._ordered_bookmarks()
        if not ordered:
            self.status_message = "no bookmarks"
            return False
        page = ordered[self.bookmark_cursor]
        if page in self.bookmarks:
            self.bookmarks.remove(page)
            self.status_message = "bookmark removed from panel"
            self._sync_bookmark_cursor_with_page()
            return True
        self.status_message = "bookmark not found"
        return False

    def jump_section_by_index(self, section_number: int) -> bool:
        if section_number <= 0:
            self.status_message = "invalid section number"
            return False
        ordered_titles = self._ordered_sections()
        if section_number > len(ordered_titles):
            self.status_message = "section out of range"
            return False
        target_title = ordered_titles[section_number - 1]
        for page_index, section_title in enumerate(self.section_titles):
            if section_title == target_title:
                self.page_index = page_index
                self.show_sections = False
                self._sync_section_cursor_with_page()
                self.status_message = "jumped to section {0}".format(section_number)
                self._sync_search_index_with_page()
                return True
        self.status_message = "section not found"
        return False

    def move_section_cursor(self, delta: int) -> bool:
        ordered_titles = self._ordered_sections()
        if not ordered_titles:
            self.status_message = "no sections"
            return False
        self.section_cursor = min(max(self.section_cursor + delta, 0), len(ordered_titles) - 1)
        self.status_message = "section focus {0}/{1}".format(self.section_cursor + 1, len(ordered_titles))
        return True

    def jump_selected_section(self) -> bool:
        ordered_titles = self._ordered_sections()
        if not ordered_titles:
            self.status_message = "no sections"
            return False
        return self.jump_section_by_index(self.section_cursor + 1)

    def move_search_result_cursor(self, delta: int) -> bool:
        if not self.search_matches:
            self.status_message = "no search results"
            return False
        self.search_result_cursor = min(max(self.search_result_cursor + delta, 0), len(self.search_matches) - 1)
        self.status_message = "search result focus {0}/{1}".format(
            self.search_result_cursor + 1,
            len(self.search_matches),
        )
        return True

    def jump_selected_search_result(self) -> bool:
        if not self.search_matches:
            self.status_message = "no search results"
            return False
        self.search_match_index = self.search_result_cursor
        self.page_index = self.search_matches[self.search_result_cursor]["page_index"]
        self.show_search_results = False
        self.status_message = self._build_search_status("jumped to result")
        return True

    def search(self, term: str) -> bool:
        normalized = term.strip()
        if not normalized:
            self.status_message = "search canceled"
            return False

        self.search_term = normalized
        self._rebuild_search_matches()
        if not self.search_matches:
            self.status_message = "search miss: {0}".format(self.search_term)
            return False

        current_index = self.search_match_index
        next_index = current_index + 1 if current_index >= 0 and current_index + 1 < len(self.search_matches) else 0
        self.search_match_index = next_index
        self.page_index = self.search_matches[next_index]["page_index"]
        self._sync_search_result_cursor()
        self.status_message = self._build_search_status("search hit")
        return True

    def clear_search(self) -> bool:
        if not self.search_term:
            self.status_message = "no active search"
            return False
        self.search_term = ""
        self.search_matches = []
        self.search_page_map = {}
        self.search_match_index = -1
        self.show_search_results = False
        self.search_result_cursor = 0
        self.status_message = "search cleared"
        return True

    def next_match(self) -> bool:
        if not self.search_matches:
            self.status_message = "no active search"
            return False
        self.search_match_index = (self.search_match_index + 1) % len(self.search_matches)
        self.page_index = self.search_matches[self.search_match_index]["page_index"]
        self._sync_search_result_cursor()
        self.status_message = self._build_search_status("next match")
        return True

    def previous_match(self) -> bool:
        if not self.search_matches:
            self.status_message = "no active search"
            return False
        self.search_match_index = (self.search_match_index - 1) % len(self.search_matches)
        self.page_index = self.search_matches[self.search_match_index]["page_index"]
        self._sync_search_result_cursor()
        self.status_message = self._build_search_status("previous match")
        return True

    def build_state(self) -> dict:
        return {
            "page_index": self.page_index,
            "skin_name": self.skin_name,
            "bookmarks": sorted(self.bookmarks),
            "search_term": self.search_term,
        }

    def build_screen(self) -> str:
        bookmark_flag = "*" if self.page_index in self.bookmarks else "-"
        search_flag = self.search_term or "none"
        match_flag = "-"
        local_flag = "-"
        section_flag = self.section_titles[self.page_index][:12] if self.section_titles else ""
        if self.search_matches and self.search_match_index >= 0:
            match_flag = "{0}/{1}".format(self.search_match_index + 1, len(self.search_matches))
            local_position = self._current_page_match_position()
            local_total = len(self.search_page_map.get(self.page_index, []))
            if local_position is not None and local_total:
                local_flag = "{0}/{1}".format(local_position + 1, local_total)

        header_text = (
            " Workframe  file={0}  skin={1}  page {2}/{3}  section={4}  mark={5}  "
            "search={6}  hit={7}  page-hit={8} "
        ).format(
            self.title[:12],
            self.skin_name,
            self.page_index + 1,
            max(self.total_pages, 1),
            section_flag,
            bookmark_flag,
            search_flag[:8],
            match_flag,
            local_flag,
        )
        header = paint(header_text, BG_NAVY, BOLD, FG_WHITE)
        overlay_flag = self._current_overlay_name()
        if overlay_flag:
            header += paint("  overlay={0} ".format(overlay_flag), FG_BLACK, BG_HIGHLIGHT)

        subheader = paint(
            " branch=main  workspace=local  mode=terminal  cursor=page:{0}  bookmarks={1} ".format(
                self.page_index + 1,
                len(self.bookmarks),
            ),
            BG_STATUS,
            FG_TEAL,
        )
        separator = paint("=" * max(len(self.title) + 96, 112), DIM, FG_SLATE)
        footer = paint(
            " n next  p prev  s skin  b mark  B mark-panel  m next-mark  g sections  R results  / search  > next-hit  < prev-hit  c clear-search  Esc close  h help  q quit ",
            BG_PANEL,
            FG_CYAN,
        )
        status = paint(" status: {0} ".format(self.status_message), FG_GREEN, BOLD)
        mode_hint = paint(
            " view={0}  search-active={1}  overlays={2} ".format(
                self.skin_name,
                "yes" if self.search_term else "no",
                self._current_overlay_name() or "none",
            ),
            FG_PURPLE,
        )

        body = "\n".join(self._build_body_lines())
        return "{0}\n{1}\n{2}\n{3}\n{2}\n{4}\n{5}\n{6}".format(
            header,
            subheader,
            separator,
            body,
            footer,
            status,
            mode_hint,
        )

    def _build_body_lines(self) -> List[str]:
        if self.show_help:
            return self._build_help_lines()
        if self.show_sections:
            return self._build_section_lines()
        if self.show_bookmarks:
            return self._build_bookmark_lines()
        if self.show_search_results:
            return self._build_search_result_lines()
        return self.current_page_lines()

    def _build_help_lines(self) -> List[str]:
        help_lines = [
            paint("workframe command reference", BOLD, FG_WHITE),
            "",
            paint("n / j / Enter", FG_AMBER) + "  next page / move down",
            paint("p / k", FG_AMBER) + "          previous page / move up",
            paint("s", FG_AMBER) + "              cycle disguise skin",
            paint("b", FG_AMBER) + "              toggle bookmark for current page",
            paint("B", FG_AMBER) + "              open bookmark panel",
            paint("m", FG_AMBER) + "              jump to next bookmark",
            paint("g", FG_AMBER) + "              toggle section list panel",
            paint("R", FG_AMBER) + "              open search results panel",
            paint("Enter", FG_AMBER) + "          jump to selected item when panel is open",
            paint("x", FG_AMBER) + "              remove selected bookmark in bookmark panel",
            paint("Esc", FG_AMBER) + "            close current panel",
            paint("/", FG_AMBER) + "              search text and jump to next hit",
            paint(">", FG_AMBER) + "              jump to next search match",
            paint("<", FG_AMBER) + "              jump to previous search match",
            paint("c", FG_AMBER) + "              clear current search state",
            paint("h / ?", FG_AMBER) + "          toggle help panel",
            paint("q", FG_AMBER) + "              quit session",
        ]
        return [_strip_ansi(line) for line in help_lines] if self.no_color else help_lines

    def _build_section_lines(self) -> List[str]:
        lines = [paint("section list", BOLD, FG_WHITE), paint("overlay: sections", FG_AMBER), ""]
        ordered = self._ordered_sections()
        current_title = self.section_titles[self.page_index] if self.section_titles else ""
        for index, title in enumerate(ordered, start=1):
            is_cursor = (index - 1) == self.section_cursor
            is_current = title == current_title
            prefix = ">>" if is_cursor else "  "
            marker = "*" if is_current else " "
            line = "{0} [{1}] {2} {3}".format(prefix, index, marker, title)
            if is_cursor:
                line = paint(line, FG_BLACK, BG_HIGHLIGHT)
            elif is_current:
                line = paint(line, FG_WHITE, BG_HIGHLIGHT_SOFT)
            lines.append(line)
        lines.append("")
        lines.append("use n/p, j/k, arrow keys to move; press Enter to jump; g or Esc to close")
        return [_strip_ansi(line) for line in lines] if self.no_color else lines

    def _build_bookmark_lines(self) -> List[str]:
        lines = [paint("bookmark list", BOLD, FG_WHITE), paint("overlay: bookmarks", FG_AMBER), ""]
        ordered = self._ordered_bookmarks()
        if not ordered:
            lines.append("no bookmarks")
        for index, page in enumerate(ordered, start=1):
            is_cursor = (index - 1) == self.bookmark_cursor
            is_current = page == self.page_index
            prefix = ">>" if is_cursor else "  "
            marker = "*" if is_current else " "
            section = self.section_titles[page] if page < len(self.section_titles) else ""
            line = "{0} [{1}] {2} page {3}  {4}".format(prefix, index, marker, page + 1, section)
            if is_cursor:
                line = paint(line, FG_BLACK, BG_HIGHLIGHT)
            elif is_current:
                line = paint(line, FG_WHITE, BG_HIGHLIGHT_SOFT)
            lines.append(line)
        lines.append("")
        lines.append("use n/p, j/k, arrow keys to move; Enter to jump; x to remove; B or Esc to close")
        return [_strip_ansi(line) for line in lines] if self.no_color else lines

    def _build_search_result_lines(self) -> List[str]:
        lines = [paint("search results", BOLD, FG_WHITE), paint("overlay: results", FG_AMBER), ""]
        if not self.search_matches:
            lines.append("no active search results")
        for index, match in enumerate(self.search_matches, start=1):
            is_cursor = (index - 1) == self.search_result_cursor
            is_current = (index - 1) == self.search_match_index
            prefix = ">>" if is_cursor else "  "
            marker = "*" if is_current else " "
            page = match["page_index"] + 1
            section = self.section_titles[match["page_index"]] if match["page_index"] < len(self.section_titles) else ""
            source_line = self.page_lines[match["page_index"]][match["line_index"]]
            snippet = source_line[:60]
            line = "{0} [{1}] {2} page {3}  {4}  {5}".format(prefix, index, marker, page, section, snippet)
            if is_cursor:
                line = paint(line, FG_BLACK, BG_HIGHLIGHT)
            elif is_current:
                line = paint(line, FG_WHITE, BG_HIGHLIGHT_SOFT)
            lines.append(line)
        lines.append("")
        lines.append("use n/p, j/k, arrow keys to move; Enter to jump; R or Esc to close")
        return [_strip_ansi(line) for line in lines] if self.no_color else lines

    def _ordered_sections(self) -> List[str]:
        ordered = []
        for title in self.section_titles:
            if title and title not in ordered:
                ordered.append(title)
        return ordered

    def _ordered_bookmarks(self) -> List[int]:
        return sorted(self.bookmarks)

    def _rebuild_search_matches(self) -> None:
        self.search_matches = []
        self.search_page_map = {}
        self.search_match_index = -1
        normalized = self.search_term.lower().strip()
        if not normalized:
            return
        for page_index, page in enumerate(self.page_lines):
            for line_index, line in enumerate(page):
                local_in_line = 0
                for _ in re.finditer(re.escape(normalized), line, re.IGNORECASE):
                    global_index = len(self.search_matches)
                    item = {
                        "global_index": global_index,
                        "page_index": page_index,
                        "line_index": line_index,
                        "line_match_index": local_in_line,
                    }
                    self.search_matches.append(item)
                    self.search_page_map.setdefault(page_index, []).append(global_index)
                    local_in_line += 1
        self._sync_search_index_with_page()

    def _sync_search_index_with_page(self) -> None:
        indexes = self.search_page_map.get(self.page_index, [])
        if indexes:
            self.search_match_index = indexes[0]

    def _sync_section_cursor_with_page(self) -> None:
        ordered = self._ordered_sections()
        current_title = self.section_titles[self.page_index] if self.section_titles else ""
        self.section_cursor = ordered.index(current_title) if current_title in ordered else 0

    def _sync_bookmark_cursor_with_page(self) -> None:
        ordered = self._ordered_bookmarks()
        if self.page_index in ordered:
            self.bookmark_cursor = ordered.index(self.page_index)
        elif ordered:
            self.bookmark_cursor = min(self.bookmark_cursor, len(ordered) - 1)
        else:
            self.bookmark_cursor = 0

    def _sync_search_result_cursor(self) -> None:
        self.search_result_cursor = self.search_match_index if self.search_match_index >= 0 else 0

    def _current_page_match_position(self):
        indexes = self.search_page_map.get(self.page_index, [])
        if self.search_match_index in indexes:
            return indexes.index(self.search_match_index)
        return None

    def _build_search_status(self, prefix: str) -> str:
        return "{0}: {1} ({2}/{3})".format(prefix, self.search_term, self.search_match_index + 1, len(self.search_matches))

    def _highlight_search(self, line: str, line_index: int) -> str:
        if not self.search_term:
            return line
        pattern = re.compile(re.escape(self.search_term), re.IGNORECASE)
        page_indexes = self.search_page_map.get(self.page_index, [])
        line_items = [self.search_matches[global_index] for global_index in page_indexes if self.search_matches[global_index]["line_index"] == line_index]
        state = {"match_counter": 0}

        def replace_match(match):
            local_counter = state["match_counter"]
            state["match_counter"] += 1
            matched_item = None
            for item in line_items:
                if item["line_match_index"] == local_counter:
                    matched_item = item
                    break
            if matched_item and matched_item["global_index"] == self.search_match_index:
                page_indexes_for_page = self.search_page_map.get(self.page_index, [])
                local_position = page_indexes_for_page.index(matched_item["global_index"]) + 1
                total_on_page = len(page_indexes_for_page)
                labeled = ">>[{0}/{1}] {2}<<".format(local_position, total_on_page, match.group(0))
                return paint(labeled, BOLD, UNDERLINE, FG_BLACK, BG_HIGHLIGHT)
            return paint(match.group(0), FG_WHITE, BG_HIGHLIGHT_SOFT)

        return pattern.sub(replace_match, line)

    def _close_panels(self) -> None:
        self.show_help = False
        self.show_sections = False
        self.show_bookmarks = False
        self.show_search_results = False

    def _any_overlay_open(self) -> bool:
        return self.show_help or self.show_sections or self.show_bookmarks or self.show_search_results

    def _current_overlay_name(self) -> str:
        if self.show_help:
            return "help"
        if self.show_sections:
            return "sections"
        if self.show_bookmarks:
            return "bookmarks"
        if self.show_search_results:
            return "results"
        return ""


def run_simple_session(session: SimpleSession) -> SimpleSession:
    while True:
        try:
            _clear_screen()
            print(session.build_screen(), end="")
            command = _read_command()
        except Exception as exc:
            session.status_message = "input failure: {0}".format(exc)
            _clear_screen()
            print(session.build_screen(), end="")
            raise

        lowered = command.lower() if isinstance(command, str) else ""
        if lowered in ("q", "quit", "exit"):
            return session
        if command == "\x1b" or lowered in ("esc", "escape"):
            session.close_overlay()
            continue
        if session.show_search_results and command == "":
            session.jump_selected_search_result()
            continue
        if session.show_bookmarks and command == "":
            session.jump_selected_bookmark()
            continue
        if session.show_sections and command == "":
            session.jump_selected_section()
            continue
        if lowered in ("n", "", "j", "down", "pagedown"):
            session.next_page()
            continue
        if lowered in ("p", "k", "up", "pageup"):
            session.previous_page()
            continue
        if lowered in ("s", "skin"):
            session.cycle_skin()
            continue
        if command == "B":
            session.toggle_bookmark_panel()
            continue
        if command == "R":
            session.toggle_search_results_panel()
            continue
        if lowered in ("b", "bookmark"):
            session.toggle_bookmark()
            continue
        if lowered in ("m", "mark"):
            session.jump_next_bookmark()
            continue
        if lowered in ("g", "goto"):
            session.toggle_sections()
            continue
        if command in (">", "."):
            session.next_match()
            continue
        if command in ("<", ","):
            session.previous_match()
            continue
        if lowered in ("c", "clear"):
            session.clear_search()
            continue
        if lowered in ("x", "delete") and session.show_bookmarks:
            session.remove_selected_bookmark()
            continue
        if command in ("h", "?", "help"):
            session.toggle_help()
            continue
        if command == "/":
            _clear_screen()
            print(session.build_screen())
            term = input("search> ").strip()
            session.search(term)
            continue
        session.status_message = "unknown command: {0}".format(command or "<empty>")


def _clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def _read_command() -> str:
    direct = _read_single_key()
    if direct is not None:
        return direct
    try:
        return input("command> ").strip()
    except EOFError:
        return "q"


def _read_single_key():
    if os.name != "nt":
        return None
    try:
        import msvcrt
    except ImportError:
        return None
    try:
        first = msvcrt.getwch()
    except Exception:
        return None
    if first in ("\r", "\n"):
        return ""
    if first == "\x1b":
        return "esc"
    if first in ("\x00", "\xe0"):
        second = msvcrt.getwch()
        return _map_extended_key(second)
    return first.strip()


def _map_extended_key(key: str) -> str:
    key_map = {
        "H": "up",
        "P": "down",
        "I": "pageup",
        "Q": "pagedown",
    }
    return key_map.get(key, "")


def _strip_ansi(text: str) -> str:
    cleaned = text
    while "\033[" in cleaned:
        start = cleaned.find("\033[")
        end = cleaned.find("m", start)
        if end == -1:
            break
        cleaned = cleaned[:start] + cleaned[end + 1:]
    return cleaned


def content_height_for_terminal(height: int) -> int:
    return max(height - FRAME_RESERVED_LINES, 4)
