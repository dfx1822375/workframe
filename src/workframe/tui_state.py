from typing import List, Optional

from workframe.skins import render_skin


SKIN_NAMES = ["inspect", "pipeline", "review"]
SEARCH_RESULTS_PAGE_SIZE = 10


class TuiReaderState(object):
    def __init__(
        self,
        page_lines: List[List[str]],
        title: str,
        skin_name: str = "inspect",
        no_color: bool = False,
        page_index: int = 0,
        section_titles: Optional[List[str]] = None,
        bookmarks: Optional[List[int]] = None,
        search_term: str = "",
    ):
        self.page_lines = page_lines or [["(empty document)"]]
        self.title = title
        self.skin_name = skin_name if skin_name in SKIN_NAMES else "inspect"
        self.no_color = no_color
        self.page_index = min(max(page_index, 0), max(len(self.page_lines) - 1, 0))
        normalized_titles = list(section_titles or [])
        page_count = len(self.page_lines)
        if len(normalized_titles) < page_count:
            normalized_titles.extend([""] * (page_count - len(normalized_titles)))
        self.section_titles = normalized_titles[:page_count]
        self.bookmarks = sorted(set(bookmarks or []))
        self.search_term = search_term
        self.search_matches = []
        self.search_match_index = -1
        self.show_search_results = False
        self.search_result_cursor = 0
        self.status_message = "ready"
        if self.search_term:
            self._rebuild_search_matches()
            self._sync_search_index_with_page()
            self._sync_search_result_cursor()

    @property
    def total_pages(self) -> int:
        return len(self.page_lines)

    def next_page(self) -> bool:
        if self.search_matches:
            return self.next_result_page()
        if self.page_index + 1 >= self.total_pages:
            self.status_message = "already at last page"
            return False
        self.page_index += 1
        self.status_message = "page advanced"
        self._sync_search_index_with_page()
        return True

    def previous_page(self) -> bool:
        if self.search_matches:
            return self.previous_result_page()
        if self.page_index <= 0:
            self.status_message = "already at first page"
            return False
        self.page_index -= 1
        self.status_message = "page moved back"
        self._sync_search_index_with_page()
        return True

    def cycle_skin(self) -> str:
        current_index = SKIN_NAMES.index(self.skin_name)
        self.skin_name = SKIN_NAMES[(current_index + 1) % len(SKIN_NAMES)]
        self.status_message = "skin changed to {0}".format(self.skin_name)
        return self.skin_name

    @property
    def bookmark_count(self) -> int:
        return len(self.bookmarks)

    @property
    def search_summary(self) -> str:
        if not self.search_term:
            return "search=none"
        if not self.search_matches or self.search_match_index < 0:
            return "search={0} hit=0/0".format(self.search_term)
        return "search={0} hit={1}/{2}".format(
            self.search_term,
            self.search_match_index + 1,
            len(self.search_matches),
        )

    @property
    def current_search_match(self):
        if not self.search_matches or self.search_match_index < 0:
            return None
        match = self.search_matches[self.search_match_index]
        return {
            "page_index": match["page_index"],
            "line_index": match["line_index"],
            "column": match["column"],
        }

    @property
    def search_result_page_index(self) -> int:
        if not self.search_matches:
            return 0
        return self.search_result_cursor // SEARCH_RESULTS_PAGE_SIZE

    @property
    def total_search_result_pages(self) -> int:
        if not self.search_matches:
            return 0
        return (len(self.search_matches) + SEARCH_RESULTS_PAGE_SIZE - 1) // SEARCH_RESULTS_PAGE_SIZE

    @property
    def search_result_page_start(self) -> int:
        return self.search_result_page_index * SEARCH_RESULTS_PAGE_SIZE

    @property
    def search_result_page_end(self) -> int:
        if not self.search_matches:
            return 0
        return min(self.search_result_page_start + SEARCH_RESULTS_PAGE_SIZE, len(self.search_matches))

    @property
    def selected_search_result_page(self) -> int:
        if not self.search_matches:
            return self.page_index
        cursor = min(max(self.search_result_cursor, 0), len(self.search_matches) - 1)
        return self.search_matches[cursor]["page_index"]

    def toggle_bookmark(self) -> bool:
        if self.page_index in self.bookmarks:
            self.bookmarks = [page for page in self.bookmarks if page != self.page_index]
            self.status_message = "bookmark removed"
            return False
        self.bookmarks = sorted(set(self.bookmarks + [self.page_index]))
        self.status_message = "bookmark added"
        return True

    def jump_next_bookmark(self) -> bool:
        if not self.bookmarks:
            self.status_message = "no bookmarks"
            return False
        for page in self.bookmarks:
            if page > self.page_index:
                self.page_index = page
                self.status_message = "jumped to next bookmark"
                self._sync_search_index_with_page()
                return True
        self.page_index = self.bookmarks[0]
        self.status_message = "wrapped to first bookmark"
        self._sync_search_index_with_page()
        return True

    def search(self, term: str) -> bool:
        normalized = term.strip()
        if not normalized:
            self.status_message = "search canceled"
            return False
        self.search_term = normalized
        self._rebuild_search_matches()
        if not self.search_matches:
            self.search_match_index = -1
            self.status_message = "search miss: {0}".format(self.search_term)
            return False
        next_index = self._next_match_index_after_page()
        self.search_match_index = next_index
        self.page_index = self.search_matches[next_index]["page_index"]
        self._sync_search_result_cursor()
        self.status_message = self._search_status("search hit")
        return True

    def clear_search(self) -> bool:
        if not self.search_term:
            self.status_message = "no active search"
            return False
        self.search_term = ""
        self.search_matches = []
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
        self.status_message = self._search_status("next match")
        return True

    def previous_match(self) -> bool:
        if not self.search_matches:
            self.status_message = "no active search"
            return False
        self.search_match_index = (self.search_match_index - 1) % len(self.search_matches)
        self.page_index = self.search_matches[self.search_match_index]["page_index"]
        self._sync_search_result_cursor()
        self.status_message = self._search_status("previous match")
        return True

    def next_result_page(self) -> bool:
        if not self.search_matches:
            self.status_message = "no active search"
            return False
        for offset in range(1, self.total_pages + 1):
            candidate = (self.page_index + offset) % self.total_pages
            match_index = self._first_match_index_on_page(candidate)
            if match_index >= 0:
                self.search_match_index = match_index
                self.page_index = candidate
                self._sync_search_result_cursor()
                self.status_message = self._search_status("next result page")
                return True
        self.status_message = "no active search"
        return False

    def previous_result_page(self) -> bool:
        if not self.search_matches:
            self.status_message = "no active search"
            return False
        for offset in range(1, self.total_pages + 1):
            candidate = (self.page_index - offset) % self.total_pages
            match_index = self._first_match_index_on_page(candidate)
            if match_index >= 0:
                self.search_match_index = match_index
                self.page_index = candidate
                self._sync_search_result_cursor()
                self.status_message = self._search_status("previous result page")
                return True
        self.status_message = "no active search"
        return False

    def toggle_search_results_panel(self) -> bool:
        if self.show_search_results:
            self.show_search_results = False
            self.status_message = "search results hidden"
            return False
        if not self.search_matches:
            self.status_message = "no search results"
            return False
        self._clamp_search_result_cursor()
        self.show_search_results = True
        self.status_message = "search results visible"
        return True

    def close_panel(self) -> bool:
        if not self.show_search_results:
            self.status_message = "no panel to close"
            return False
        self.show_search_results = False
        self.status_message = "panel closed"
        return True

    def move_search_result_cursor(self, delta: int) -> bool:
        if not self.search_matches:
            self.status_message = "no search results"
            return False
        self.search_result_cursor = min(
            max(self.search_result_cursor + delta, 0),
            len(self.search_matches) - 1,
        )
        self.status_message = "search result focus {0}/{1}".format(
            self.search_result_cursor + 1,
            len(self.search_matches),
        )
        return True

    def move_search_result_page(self, delta: int) -> bool:
        if not self.search_matches:
            self.status_message = "no search results"
            return False
        target_page = min(
            max(self.search_result_page_index + delta, 0),
            self.total_search_result_pages - 1,
        )
        self.search_result_cursor = target_page * SEARCH_RESULTS_PAGE_SIZE
        self._clamp_search_result_cursor()
        self.status_message = "search result page {0}/{1}".format(
            self.search_result_page_index + 1,
            self.total_search_result_pages,
        )
        return True

    def jump_selected_search_result(self) -> bool:
        if not self.search_matches:
            self.status_message = "no search results"
            return False
        self.search_match_index = min(
            max(self.search_result_cursor, 0),
            len(self.search_matches) - 1,
        )
        self.page_index = self.search_matches[self.search_match_index]["page_index"]
        self.show_search_results = False
        self.status_message = self._search_status("jumped to result")
        return True

    def search_result_lines(self) -> List[str]:
        lines = ["search results"]
        if not self.search_matches:
            lines.append("term={0} results 0/0 page 0/0".format(self.search_term or "none"))
            lines.append("")
            lines.append("no active search results")
            lines.append("")
            lines.append("press r or Esc to close")
            return lines
        start = self.search_result_page_start
        end = self.search_result_page_end
        lines.append(
            "term={0} results {1}-{2}/{3} page {4}/{5}".format(
                self.search_term or "none",
                start + 1,
                end,
                len(self.search_matches),
                self.search_result_page_index + 1,
                self.total_search_result_pages,
            )
        )
        lines.append("")
        for absolute_index, match in enumerate(self.search_matches[start:end], start=start):
            display_index = absolute_index + 1
            is_cursor = absolute_index == self.search_result_cursor
            is_current = absolute_index == self.search_match_index
            prefix = ">>" if is_cursor else "  "
            marker = "*" if is_current else " "
            page_index = match["page_index"]
            section = self.section_titles[page_index] if page_index < len(self.section_titles) else ""
            source_line = self.page_lines[page_index][match["line_index"]]
            snippet = _clip_line(source_line.strip(), 52)
            lines.append(
                "{0} [{1}] {2} page {3} line {4} {5} {6}".format(
                    prefix,
                    display_index,
                    marker,
                    page_index + 1,
                    match["line_index"] + 1,
                    section,
                    snippet,
                ).strip()
            )
        lines.append("")
        lines.append("Up/Down select | Left/Right result page | Enter jump | r/Esc close")
        return lines

    def render_current_page(self) -> str:
        rendered = render_skin(self.page_lines[self.page_index], self.skin_name)
        if self.no_color:
            rendered = [_strip_ansi(line) for line in rendered]
        return "\n".join(rendered)

    def build_state(self) -> dict:
        return {
            "page_index": self.page_index,
            "skin_name": self.skin_name,
            "bookmarks": sorted(self.bookmarks),
            "search_term": self.search_term,
        }

    def _rebuild_search_matches(self) -> None:
        normalized = self.search_term.lower()
        matches = []
        for page_index, lines in enumerate(self.page_lines):
            for line_index, line in enumerate(lines):
                start = 0
                text = line.lower()
                while normalized:
                    found = text.find(normalized, start)
                    if found == -1:
                        break
                    matches.append(
                        {
                            "page_index": page_index,
                            "line_index": line_index,
                            "column": found,
                        }
                    )
                    start = found + len(normalized)
        self.search_matches = matches

    def _next_match_index_after_page(self) -> int:
        for index, match in enumerate(self.search_matches):
            if match["page_index"] > self.page_index:
                return index
        return 0

    def _sync_search_index_with_page(self) -> None:
        if not self.search_matches:
            self.search_match_index = -1
            self._sync_search_result_cursor()
            return
        match_index = self._first_match_index_on_page(self.page_index)
        if match_index >= 0:
            self.search_match_index = match_index
            self._sync_search_result_cursor()

    def _first_match_index_on_page(self, page_index: int) -> int:
        for index, match in enumerate(self.search_matches):
            if match["page_index"] == page_index:
                return index
        return -1

    def _sync_search_result_cursor(self) -> None:
        if self.search_match_index >= 0:
            self.search_result_cursor = self.search_match_index
        else:
            self.search_result_cursor = 0

    def _clamp_search_result_cursor(self) -> None:
        if not self.search_matches:
            self.search_result_cursor = 0
            return
        self.search_result_cursor = min(
            max(self.search_result_cursor, 0),
            len(self.search_matches) - 1,
        )

    def _search_status(self, prefix: str) -> str:
        return "{0}: {1} {2}/{3}".format(
            prefix,
            self.search_term,
            self.search_match_index + 1,
            len(self.search_matches),
        )


def _strip_ansi(text: str) -> str:
    cleaned = text
    while "\033[" in cleaned:
        start = cleaned.find("\033[")
        end = cleaned.find("m", start)
        if end == -1:
            break
        cleaned = cleaned[:start] + cleaned[end + 1:]
    return cleaned


def _clip_line(value: str, limit: int) -> str:
    text = str(value)
    if len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    return text[: limit - 1] + "."
