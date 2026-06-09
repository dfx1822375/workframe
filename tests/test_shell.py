from workframe.shell import SimpleSession, _map_extended_key


def test_simple_session_moves_between_pages():
    session = SimpleSession(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        skin_name="inspect",
    )

    assert session.page_index == 0
    assert session.next_page() is True
    assert session.page_index == 1
    assert session.previous_page() is True
    assert session.page_index == 0


def test_simple_session_builds_full_screen():
    session = SimpleSession(page_lines=[["alpha"]], title="demo", skin_name="pipeline")
    screen = session.build_screen()
    assert "Workframe" in screen
    assert "skin=pipeline" in screen
    assert "alpha" in screen
    assert "q quit" in screen
    assert "\033[" in screen


def test_simple_session_cycles_skin():
    session = SimpleSession(page_lines=[["alpha"]], title="demo", skin_name="inspect")
    assert session.cycle_skin() == "pipeline"
    assert session.cycle_skin() == "review"
    assert session.cycle_skin() == "inspect"


def test_simple_session_toggles_help_panel():
    session = SimpleSession(page_lines=[["alpha"]], title="demo", skin_name="inspect")
    assert session.show_help is False
    assert session.toggle_help() is True
    screen = session.build_screen()
    assert "workframe command reference" in screen
    assert "cycle disguise skin" in screen


def test_map_extended_key_converts_arrows():
    assert _map_extended_key("H") == "up"
    assert _map_extended_key("P") == "down"
    assert _map_extended_key("I") == "pageup"
    assert _map_extended_key("Q") == "pagedown"


def test_simple_session_toggles_bookmark():
    session = SimpleSession(page_lines=[["alpha"]], title="demo", skin_name="inspect")
    assert session.toggle_bookmark() is True
    assert 0 in session.bookmarks
    assert session.toggle_bookmark() is False
    assert 0 not in session.bookmarks


def test_simple_session_jumps_to_next_bookmark():
    session = SimpleSession(
        page_lines=[["alpha"], ["beta"], ["gamma"]],
        title="demo",
        skin_name="inspect",
        bookmarks=set([2]),
    )
    assert session.jump_next_bookmark() is True
    assert session.page_index == 2


def test_simple_session_searches_forward_and_wraps():
    session = SimpleSession(
        page_lines=[["alpha"], ["beta target"], ["gamma"]],
        title="demo",
        skin_name="inspect",
        page_index=2,
    )
    assert session.search("target") is True
    assert session.page_index == 1
    assert session.search_term == "target"


def test_simple_session_cycles_next_and_previous_matches():
    session = SimpleSession(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
        page_index=0,
    )
    assert session.search("target") is True
    assert session.page_index == 2
    assert session.next_match() is True
    assert session.page_index == 0
    assert session.previous_match() is True
    assert session.page_index == 2


def test_simple_session_highlights_search_hits():
    session = SimpleSession(
        page_lines=[["alpha target"]],
        title="demo",
        skin_name="inspect",
        search_term="target",
    )
    lines = session.current_page_lines()
    assert "\033[" in lines[0]
    assert "target" in lines[0].lower()


def test_simple_session_counts_global_search_matches():
    session = SimpleSession(
        page_lines=[["target alpha", "target beta"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
    )
    assert session.search("target") is True
    assert len(session.search_matches) == 3
    assert session.search_match_index == 1


def test_simple_session_can_clear_search():
    session = SimpleSession(
        page_lines=[["target alpha"]],
        title="demo",
        skin_name="inspect",
        search_term="target",
    )
    assert session.clear_search() is True
    assert session.search_term == ""
    assert session.search_matches == []
    assert session.search_match_index == -1


def test_only_current_match_gets_current_marker_on_same_page():
    session = SimpleSession(
        page_lines=[["target one", "target two"]],
        title="demo",
        skin_name="inspect",
    )
    assert session.search("target") is True
    session.previous_match()
    lines = session.current_page_lines()
    joined = "\n".join(lines)
    assert joined.count(">>[") == 1


def test_simple_session_can_jump_to_section():
    session = SimpleSession(
        page_lines=[["a"], ["b"], ["c"]],
        title="demo",
        skin_name="inspect",
        section_titles=["Intro", "Middle", "End"],
    )
    assert session.jump_section_by_index(2) is True
    assert session.page_index == 1


def test_simple_session_moves_section_cursor():
    session = SimpleSession(
        page_lines=[["a"], ["b"], ["c"]],
        title="demo",
        skin_name="inspect",
        section_titles=["Intro", "Middle", "End"],
    )
    session.toggle_sections()
    assert session.section_cursor == 0
    assert session.move_section_cursor(1) is True
    assert session.section_cursor == 1
    assert session.jump_selected_section() is True
    assert session.page_index == 1


def test_simple_session_can_open_bookmark_panel_and_jump():
    session = SimpleSession(
        page_lines=[["a"], ["b"], ["c"]],
        title="demo",
        skin_name="inspect",
        bookmarks=set([0, 2]),
    )
    assert session.toggle_bookmark_panel() is True
    assert session.bookmark_cursor == 0
    assert session.move_bookmark_cursor(1) is True
    assert session.bookmark_cursor == 1
    assert session.jump_selected_bookmark() is True
    assert session.page_index == 2


def test_simple_session_can_remove_selected_bookmark():
    session = SimpleSession(
        page_lines=[["a"], ["b"], ["c"]],
        title="demo",
        skin_name="inspect",
        bookmarks=set([0, 2]),
        page_index=2,
    )
    assert session.toggle_bookmark_panel() is True
    session.bookmark_cursor = 1
    assert session.remove_selected_bookmark() is True
    assert 2 not in session.bookmarks


def test_simple_session_can_open_search_results_and_jump():
    session = SimpleSession(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
    )
    assert session.search("target") is True
    assert session.toggle_search_results_panel() is True
    assert session.search_result_cursor == 1
    assert session.move_search_result_cursor(-1) is True
    assert session.search_result_cursor == 0
    assert session.jump_selected_search_result() is True
    assert session.page_index == 0


def test_close_overlay_hides_active_panel():
    session = SimpleSession(
        page_lines=[["a"], ["b"]],
        title="demo",
        skin_name="inspect",
        bookmarks=set([0]),
    )
    assert session.toggle_bookmark_panel() is True
    assert session.show_bookmarks is True
    assert session.close_overlay() is True
    assert session.show_bookmarks is False


def test_opening_one_panel_closes_others():
    session = SimpleSession(
        page_lines=[["a"], ["b"]],
        title="demo",
        skin_name="inspect",
        bookmarks=set([0]),
        section_titles=["Intro", "End"],
    )
    assert session.toggle_sections() is True
    assert session.show_sections is True
    assert session.toggle_bookmark_panel() is True
    assert session.show_bookmarks is True
    assert session.show_sections is False
