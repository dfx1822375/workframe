from workframe.tui_state import TuiReaderState


def test_tui_state_clamps_initial_page():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        skin_name="inspect",
        page_index=99,
    )

    assert state.page_index == 1
    assert state.total_pages == 2


def test_tui_state_normalizes_section_titles_to_page_count():
    padded = TuiReaderState(
        page_lines=[["alpha"], ["beta"], ["gamma"]],
        title="demo",
        section_titles=["Intro"],
    )
    trimmed = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        section_titles=["Intro", "Middle", "Extra"],
    )
    defaulted = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
    )

    assert padded.section_titles == ["Intro", "", ""]
    assert trimmed.section_titles == ["Intro", "Middle"]
    assert defaulted.section_titles == ["", ""]


def test_tui_state_moves_between_pages_and_reports_edges():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        skin_name="inspect",
    )

    assert state.previous_page() is False
    assert state.page_index == 0
    assert state.status_message == "already at first page"

    assert state.next_page() is True
    assert state.page_index == 1
    assert state.status_message == "page advanced"

    assert state.next_page() is False
    assert state.page_index == 1
    assert state.status_message == "already at last page"


def test_tui_state_cycles_skin_without_changing_page():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        skin_name="inspect",
        page_index=1,
    )

    assert state.cycle_skin() == "pipeline"
    assert state.page_index == 1
    assert state.cycle_skin() == "review"
    assert state.cycle_skin() == "inspect"


def test_tui_state_builds_persistable_state():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        skin_name="review",
        page_index=1,
        bookmarks=[0, 2],
        search_term="needle",
    )

    assert state.build_state() == {
        "page_index": 1,
        "skin_name": "review",
        "bookmarks": [0, 2],
        "search_term": "needle",
    }


def test_tui_state_can_render_plain_text_without_ansi():
    state = TuiReaderState(
        page_lines=[["alpha"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )

    rendered = state.render_current_page()

    assert "alpha" in rendered
    assert "\033[" not in rendered


def test_tui_state_toggles_bookmark_and_persists_sorted_bookmarks():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"], ["gamma"]],
        title="demo",
        page_index=1,
        bookmarks=[2],
    )

    assert state.toggle_bookmark() is True
    assert state.bookmarks == [1, 2]
    assert state.toggle_bookmark() is False
    assert state.bookmarks == [2]
    assert state.build_state()["bookmarks"] == [2]


def test_tui_state_jumps_to_next_bookmark_and_wraps():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"], ["gamma"]],
        title="demo",
        bookmarks=[0, 2],
        page_index=1,
    )

    assert state.jump_next_bookmark() is True
    assert state.page_index == 2
    assert state.jump_next_bookmark() is True
    assert state.page_index == 0


def test_tui_state_searches_and_cycles_matches():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        page_index=0,
    )

    assert state.search("target") is True
    assert state.page_index == 2
    assert state.search_term == "target"
    assert len(state.search_matches) == 2

    assert state.next_match() is True
    assert state.page_index == 0
    assert state.previous_match() is True
    assert state.page_index == 2


def test_tui_state_page_navigation_stays_on_search_results_when_search_is_active():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        page_index=0,
    )
    state.search("target")

    assert state.page_index == 2
    assert state.next_page() is True
    assert state.page_index == 0
    assert state.previous_page() is True
    assert state.page_index == 2


def test_tui_state_page_navigation_skips_same_page_search_matches():
    state = TuiReaderState(
        page_lines=[
            ["alpha target", "again target"],
            ["beta"],
            ["gamma target"],
        ],
        title="demo",
        page_index=0,
    )
    state.search("target")

    assert state.page_index == 2
    assert state.next_page() is True
    assert state.page_index == 0
    assert state.current_search_match == {
        "page_index": 0,
        "line_index": 0,
        "column": 6,
    }
    assert state.next_match() is True
    assert state.page_index == 0
    assert state.current_search_match == {
        "page_index": 0,
        "line_index": 1,
        "column": 6,
    }


def test_tui_state_reports_search_miss_and_can_clear_search():
    state = TuiReaderState(
        page_lines=[["alpha target"]],
        title="demo",
        search_term="target",
    )

    assert state.search("missing") is False
    assert state.status_message == "search miss: missing"
    assert state.clear_search() is True
    assert state.search_term == ""
    assert state.search_matches == []
    assert state.search_match_index == -1


def test_tui_state_header_metrics_describe_bookmark_and_search_state():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"]],
        title="demo",
        bookmarks=[0],
    )
    state.search("target")

    assert state.bookmark_count == 1
    assert state.search_summary == "search=target hit=2/2"


def test_tui_state_exposes_current_search_match():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
    )
    state.search("target")

    assert state.current_search_match == {
        "page_index": 2,
        "line_index": 0,
        "column": 6,
    }


def test_tui_state_can_open_move_and_jump_search_results_panel():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"], ["gamma target"]],
        title="demo",
    )
    state.search("target")

    assert state.toggle_search_results_panel() is True
    assert state.show_search_results is True
    assert state.search_result_cursor == state.search_match_index

    assert state.move_search_result_cursor(1) is True
    selected_cursor = state.search_result_cursor
    assert state.jump_selected_search_result() is True

    assert state.show_search_results is False
    assert state.page_index == selected_cursor
    assert state.search_match_index == selected_cursor
    assert state.status_message.startswith("jumped to result")


def test_tui_state_search_results_selection_does_not_jump_until_enter():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"], ["gamma target"]],
        title="demo",
        page_index=0,
    )
    state.search("target")
    original_page = state.page_index
    original_match = state.search_match_index

    assert state.toggle_search_results_panel() is True
    assert state.search_result_cursor == original_match
    assert state.search_summary == "search=target hit={0}/3".format(original_match + 1)

    assert state.move_search_result_cursor(2) is True
    assert state.search_result_cursor == min(original_match + 2, 2)
    assert state.search_match_index == original_match
    assert state.page_index == original_page

    assert state.jump_selected_search_result() is True
    assert state.search_match_index == state.search_result_cursor
    assert state.page_index == state.search_matches[state.search_result_cursor]["page_index"]


def test_tui_state_search_result_cursor_stops_at_edges():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"], ["gamma target"]],
        title="demo",
    )
    state.search("target")
    state.toggle_search_results_panel()
    state.search_result_cursor = len(state.search_matches) - 1

    assert state.move_search_result_cursor(1) is True
    assert state.search_result_cursor == len(state.search_matches) - 1

    state.search_result_cursor = 0
    assert state.move_search_result_cursor(-1) is True
    assert state.search_result_cursor == 0


def test_tui_state_builds_search_result_lines_with_context():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        section_titles=["Intro", "Middle", "End"],
    )
    state.search("target")
    state.toggle_search_results_panel()

    lines = state.search_result_lines()

    assert lines[0] == "search results"
    assert "page 1" in "\n".join(lines)
    assert "Intro" in "\n".join(lines)
    assert "alpha target" in "\n".join(lines)
    assert "Enter jump" in lines[-1]


def test_tui_state_paginates_search_result_lines():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
    )
    state.search("target")
    state.toggle_search_results_panel()

    lines = state.search_result_lines()

    assert "results 1-10/12 page 1/2" in lines[1]
    assert "[1]" in "\n".join(lines)
    assert "[10]" in "\n".join(lines)
    assert "[11]" not in "\n".join(lines)

    assert state.move_search_result_page(1) is True
    lines = state.search_result_lines()

    assert state.search_result_cursor == 10
    assert state.search_match_index == 1
    assert state.page_index == 1
    assert "results 11-12/12 page 2/2" in lines[1]
    assert "[11]" in "\n".join(lines)
    assert "[12]" in "\n".join(lines)
    assert "[10]" not in "\n".join(lines)


def test_tui_state_search_result_page_navigation_clamps_at_edges():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
    )
    state.search("target")
    original_page = state.page_index
    original_match = state.search_match_index
    state.toggle_search_results_panel()

    assert state.move_search_result_page(-1) is True
    assert state.search_result_cursor == 0
    assert state.search_match_index == original_match
    assert state.page_index == original_page

    assert state.move_search_result_page(1) is True
    assert state.search_result_cursor == 10

    assert state.move_search_result_page(1) is True
    assert state.search_result_cursor == 10
    assert state.search_match_index == original_match
    assert state.page_index == original_page


def test_tui_state_search_results_panel_preserves_cursor_without_jumping_on_close():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
        page_index=0,
    )
    state.search("target")
    original_page = state.page_index
    original_match = state.search_match_index

    assert state.toggle_search_results_panel() is True
    assert state.move_search_result_page(1) is True
    assert state.search_result_cursor == 10
    assert state.page_index == original_page
    assert state.search_match_index == original_match

    assert state.close_panel() is True
    assert state.show_search_results is False
    assert state.search_result_cursor == 10
    assert state.page_index == original_page
    assert state.search_match_index == original_match

    assert state.toggle_search_results_panel() is True
    assert state.search_result_cursor == 10
    assert ">> [11]" in "\n".join(state.search_result_lines())

    assert state.jump_selected_search_result() is True
    assert state.show_search_results is False
    assert state.search_match_index == 10
    assert state.page_index == 10


def test_tui_state_closes_search_results_panel_when_search_is_cleared():
    state = TuiReaderState(
        page_lines=[["alpha target"]],
        title="demo",
    )
    state.search("target")
    state.toggle_search_results_panel()

    assert state.clear_search() is True

    assert state.show_search_results is False
    assert state.search_result_cursor == 0
