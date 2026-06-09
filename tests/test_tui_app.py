from textual.containers import VerticalScroll
from textual.widgets import Input, Static

from workframe.tui import ReaderScroll, WorkframeTuiApp
from workframe.tui_state import TuiReaderState


def static_text(widget):
    renderable = getattr(widget, "renderable", None)
    if renderable is None:
        render = getattr(widget, "render", None)
        renderable = render() if callable(render) else ""
    return str(renderable)


def is_current_search_highlight(style):
    style_text = str(style)
    return (
        (getattr(style, "bold", False) is True or "bold" in style_text)
        and (
            "bright_yellow" in style_text
            or "ansi_bright_yellow" in style_text
            or (getattr(style, "reverse", False) is True or "reverse" in style_text)
        )
        and (getattr(style, "underline", False) is True or "underline" in style_text)
    )


def is_result_selection_highlight(style):
    style_text = str(style)
    return (
        (getattr(style, "bold", False) is True or "bold" in style_text)
        and (getattr(style, "reverse", False) is True or "reverse" in style_text)
        and (getattr(style, "underline", False) is True or "underline" in style_text)
    )


def make_app():
    state = TuiReaderState(
        page_lines=[["alpha"], ["beta"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    return WorkframeTuiApp(state)


def test_tui_header_looks_like_work_context():
    app = make_app()

    header = app._header_text()

    assert "Workframe" in header
    assert "page=1/2" in header
    assert "skin=inspect" in header
    assert "file=demo" in header
    assert "marks=0" in header
    assert "search=none" in header
    assert len(header) <= 72


def test_tui_header_clips_long_file_and_status_for_one_line_bar():
    state = TuiReaderState(
        page_lines=[["alpha"]],
        title="very-long-file-name-that-would-overflow-the-terminal",
        skin_name="pipeline",
        no_color=True,
    )
    state.status_message = "already at last page with extra details"
    app = WorkframeTuiApp(state)

    header = app._header_text()

    assert "page=1/1" in header
    assert len(header) <= 72


def test_tui_footer_looks_like_task_status_bar():
    app = make_app()

    footer = app._footer_text()

    assert "repo=workframe" in footer
    assert "task=reader.pipeline" in footer
    assert "wf=01" in footer
    assert "L/R pg" in footer
    assert "U/D scroll" in footer
    assert "r" in footer
    assert "q" in footer
    assert len(footer) <= 72


def test_tui_footer_describes_search_and_results_modes():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"]],
        title="demo",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    assert "U/D hits" in app._footer_text()

    state.toggle_search_results_panel()

    assert "res 2/2" in app._footer_text()
    assert "set=1/1" in app._footer_text()
    assert "pg=2" in app._footer_text()
    assert len(app._footer_text()) <= 72


def test_tui_css_keeps_stable_textual_layout():
    css = WorkframeTuiApp.CSS

    assert "Screen" in css
    assert "#reader-scroll" in css
    assert "padding: 0 1;" in css
    assert "dock: top;" not in css
    assert "dock: bottom;" not in css
    assert "padding: 0 0;" not in css
    assert "height: auto;" not in css
    assert "height: 100%;" not in css
    assert "padding-bottom: 2;" in css


def test_tui_app_up_down_bindings_override_reader_scroll():
    bindings = {getattr(binding, "key", ""): binding for binding in WorkframeTuiApp.BINDINGS}

    assert getattr(bindings["up"], "priority", False) is True
    assert getattr(bindings["down"], "priority", False) is True


async def test_tui_app_mounts_initial_page():
    app = make_app()

    async with app.run_test(size=(100, 30)):
        header = app.query_one("#top-status", Static)
        body = app.query_one("#reader-body", Static)
        footer = app.query_one("#command-bar", Static)

        assert "page=1/2" in static_text(header)
        assert "alpha" in static_text(body)
        assert "q" in static_text(footer)
        assert "L/R pg" in static_text(footer)


async def test_tui_app_next_and_previous_page_keys_update_body():
    app = make_app()

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("right")
        await pilot.pause()

        assert app.state.page_index == 1
        assert "beta" in static_text(app.query_one("#reader-body", Static))

        await pilot.press("left")
        await pilot.pause()

        assert app.state.page_index == 0
        assert "alpha" in static_text(app.query_one("#reader-body", Static))


async def test_tui_app_cycles_skin_and_keeps_current_page():
    app = make_app()

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("n")
        await pilot.press("s")
        await pilot.pause()

        assert app.state.page_index == 1
        assert app.state.skin_name == "pipeline"
        assert "skin=pipeline" in static_text(app.query_one("#top-status", Static))


async def test_tui_app_bookmark_keys_update_state_and_header():
    app = make_app()

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("b")
        await pilot.pause()

        assert app.state.bookmarks == [0]
        assert "marks=1" in static_text(app.query_one("#top-status", Static))

        await pilot.press("right")
        await pilot.press("m")
        await pilot.pause()

        assert app.state.page_index == 0


async def test_tui_app_search_input_and_match_keys_update_page():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("/")
        await pilot.press("t", "a", "r", "g", "e", "t")
        await pilot.press("enter")
        await pilot.pause()

        assert app.state.search_term == "target"
        assert app.state.page_index == 2
        assert "hit=2/2" in static_text(app.query_one("#top-status", Static))

        await pilot.press(">")
        await pilot.pause()

        assert app.state.page_index == 0

        await pilot.press("c")
        await pilot.pause()

        assert app.state.search_term == ""
        assert "search=none" in static_text(app.query_one("#top-status", Static))


async def test_tui_app_up_down_scroll_reader_after_search_is_cleared(monkeypatch):
    long_page = ["line {0}".format(index) for index in range(80)]
    state = TuiReaderState(
        page_lines=[long_page, ["beta target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(80, 10)) as pilot:
        reader_scroll = app.query_one("#reader-scroll", VerticalScroll)
        scroll_calls = []

        def record_scroll_relative(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        monkeypatch.setattr(reader_scroll, "scroll_relative", record_scroll_relative)

        await pilot.press("c")
        await pilot.press("down")
        await pilot.pause()

        assert app.state.search_matches == []
        assert app.state.page_index == 1
        assert scroll_calls
        assert scroll_calls[-1][1]["y"] > 0
        assert scroll_calls[-1][1]["animate"] is False


async def test_tui_app_up_down_jump_between_search_results():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("down")
        await pilot.pause()

        assert app.state.page_index == 0

        await pilot.press("up")
        await pilot.pause()

        assert app.state.page_index == 2


async def test_tui_app_right_left_jump_between_search_result_pages():
    state = TuiReaderState(
        page_lines=[
            ["alpha target", "again target"],
            ["beta"],
            ["gamma target"],
        ],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("right")
        await pilot.pause()

        assert app.state.page_index == 0
        assert app.state.current_search_match == {
            "page_index": 0,
            "line_index": 0,
            "column": 6,
        }

        await pilot.press("down")
        await pilot.pause()

        assert app.state.page_index == 0
        assert app.state.current_search_match == {
            "page_index": 0,
            "line_index": 1,
            "column": 6,
        }

        await pilot.press("left")
        await pilot.pause()

        assert app.state.page_index == 2


async def test_tui_app_search_results_panel_can_jump_to_selected_result():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        assert app.state.show_search_results is True
        assert "search results" in static_text(app.query_one("#reader-body", Static))
        assert "gamma target" in static_text(app.query_one("#reader-body", Static))

        await pilot.press("up")
        await pilot.press("enter")
        await pilot.pause()

        assert app.state.show_search_results is False
        assert app.state.page_index == 0
        assert app.state.current_search_match == {
            "page_index": 0,
            "line_index": 0,
            "column": 6,
        }


async def test_tui_app_search_results_panel_down_stops_at_last_selection():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        app.state.search_result_cursor = len(app.state.search_matches) - 1
        app._refresh_screen()
        await pilot.pause()

        assert app.state.search_result_cursor == len(app.state.search_matches) - 1

        await pilot.press("down")
        await pilot.pause()

        assert app.state.search_result_cursor == len(app.state.search_matches) - 1
        body_text = static_text(app.query_one("#reader-body", Static))
        assert ">> [3]" in body_text


async def test_tui_app_search_results_panel_left_right_change_result_pages():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        await pilot.press("right")
        await pilot.pause()

        assert app.state.search_result_cursor == 10
        assert "results 11-12/12 page 2/2" in static_text(app.query_one("#reader-body", Static))

        await pilot.press("left")
        await pilot.pause()

        assert app.state.search_result_cursor == 0
        assert "results 1-10/12 page 1/2" in static_text(app.query_one("#reader-body", Static))


async def test_tui_app_search_results_panel_updates_bars_when_selection_moves():
    pages = [["line {0} target".format(index)] for index in range(30)]
    state = TuiReaderState(
        page_lines=pages,
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        original_page = app.state.page_index
        original_match = app.state.search_match_index
        for _ in range(8):
            await pilot.press("down")
        await pilot.pause()

        header = static_text(app.query_one("#top-status", Static))
        footer = static_text(app.query_one("#command-bar", Static))

        assert app.state.search_result_cursor == original_match + 8
        assert app.state.page_index == original_page
        assert app.state.search_match_index == original_match
        assert "page={0}/30".format(original_page + 1) in header
        assert "hit={0}/30".format(original_match + 1) in header
        assert "res {0}/30".format(app.state.search_result_cursor + 1) in footer
        assert "pg={0}".format(app.state.selected_search_result_page + 1) in footer


async def test_tui_app_search_results_panel_renders_only_current_result_page():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        body_text = static_text(app.query_one("#reader-body", Static))
        assert "results 1-10/12 page 1/2" in body_text
        assert "[10]" in body_text
        assert "[11]" not in body_text

        await pilot.press("right")
        await pilot.pause()

        body_text = static_text(app.query_one("#reader-body", Static))
        assert "results 11-12/12 page 2/2" in body_text
        assert ">> [11]" in body_text
        assert "[10]" not in body_text


async def test_tui_app_search_results_panel_highlights_selected_result_row():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"], ["gamma target"]],
        title="demo",
        skin_name="inspect",
        no_color=False,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        renderable = app._search_results_renderable()
        spans = [span for span in renderable.spans if is_result_selection_highlight(span.style)]

        assert spans
        selected_text = renderable.plain[spans[0].start : spans[0].end]
        assert "[{0}]".format(app.state.search_result_cursor + 1) in selected_text

        await pilot.press("down")
        await pilot.pause()

        renderable = app._search_results_renderable()
        spans = [span for span in renderable.spans if is_result_selection_highlight(span.style)]
        selected_text = renderable.plain[spans[0].start : spans[0].end]
        assert "[{0}]".format(app.state.search_result_cursor + 1) in selected_text


async def test_tui_app_handles_search_result_direction_keys_directly():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    state.toggle_search_results_panel()
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        start_cursor = state.search_result_cursor

        assert app._handle_search_results_key("down") is True
        await pilot.pause()
        assert state.search_result_cursor == start_cursor + 1

        assert app._handle_search_results_key("left") is True
        await pilot.pause()
        assert state.search_result_cursor == 0

        assert app._handle_search_results_key("right") is True
        await pilot.pause()
        assert state.search_result_cursor == 10


async def test_reader_scroll_forwards_direction_keys_to_search_results_panel():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        reader_scroll = app.query_one("#reader-scroll", ReaderScroll)
        start_cursor = app.state.search_result_cursor

        reader_scroll.action_reader_down()
        assert app.state.search_result_cursor == start_cursor + 1

        reader_scroll.action_reader_left()
        assert app.state.search_result_cursor == 0

        reader_scroll.action_reader_right()
        assert app.state.search_result_cursor == 10


async def test_tui_app_scrolls_search_results_to_selected_row(monkeypatch):
    pages = [["line {0} target".format(index)] for index in range(30)]
    state = TuiReaderState(
        page_lines=pages,
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    state.toggle_search_results_panel()
    state.search_result_cursor = 20
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 10)):
        reader_scroll = app.query_one("#reader-scroll", ReaderScroll)
        scroll_calls = []
        home_calls = []

        def record_scroll_to(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        def record_scroll_home(*args, **kwargs):
            home_calls.append((args, kwargs))

        monkeypatch.setattr(reader_scroll, "scroll_to", record_scroll_to)
        monkeypatch.setattr(reader_scroll, "scroll_home", record_scroll_home)

        app._scroll_reader_focus()

        assert not home_calls
        assert scroll_calls
        assert scroll_calls[-1][1]["y"] == 0


async def test_tui_app_focuses_reader_when_search_results_panel_opens():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        reader_scroll = app.query_one("#reader-scroll", ReaderScroll)
        assert app.focused is reader_scroll


async def test_tui_app_escape_closes_search_results_panel():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta target"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        await pilot.pause()

        assert app.state.show_search_results is True

        await pilot.press("escape")
        await pilot.pause()

        assert app.state.show_search_results is False
        assert "search results" not in static_text(app.query_one("#reader-body", Static))


async def test_tui_app_r_closes_results_without_committing_selected_result():
    state = TuiReaderState(
        page_lines=[["line {0} target".format(index)] for index in range(12)],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("r")
        original_page = app.state.page_index
        original_match = app.state.search_match_index

        await pilot.press("right")
        await pilot.press("r")
        await pilot.pause()

        assert app.state.show_search_results is False
        assert app.state.search_result_cursor == 10
        assert app.state.page_index == original_page
        assert app.state.search_match_index == original_match

        await pilot.press("r")
        await pilot.pause()

        assert app.state.show_search_results is True
        assert ">> [11]" in static_text(app.query_one("#reader-body", Static))


async def test_tui_app_passes_current_search_match_to_rich_renderer():
    state = TuiReaderState(
        page_lines=[["alpha target"], ["beta"], ["gamma target"]],
        title="demo",
        skin_name="pipeline",
        no_color=False,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(100, 30)):
        body = app.query_one("#reader-body", Static)
        renderable = getattr(body, "renderable", None)
        if renderable is None:
            render = getattr(body, "render", None)
            renderable = render() if callable(render) else None

        highlighted = [
            span
            for span in renderable.spans
            if is_current_search_highlight(span.style)
        ]
        assert highlighted
        assert any(is_current_search_highlight(span.style) for span in highlighted)
        assert ">target<" in renderable.plain


async def test_tui_app_quit_returns_persistable_state():
    app = make_app()

    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("n")
        await pilot.press("q")

    assert app.return_value == {
        "page_index": 1,
        "skin_name": "inspect",
        "bookmarks": [],
        "search_term": "",
    }


async def test_tui_app_uses_native_rich_skin_output():
    state = TuiReaderState(
        page_lines=[["alpha"]],
        title="demo",
        skin_name="pipeline",
        no_color=False,
    )
    app = WorkframeTuiApp(state)

    assert app.state.no_color is False

    async with app.run_test(size=(100, 30)):
        body = app.query_one("#reader-body", Static)
        rendered = static_text(body)

        assert "[worker-" in rendered
        assert "reader.pipeline" in rendered
        assert "\033[" not in rendered


async def test_tui_app_resets_reader_scroll_after_page_change(monkeypatch):
    long_page = ["line {0}".format(index) for index in range(80)]
    state = TuiReaderState(
        page_lines=[long_page, ["beta"]],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(80, 10)) as pilot:
        reader_scroll = app.query_one("#reader-scroll", VerticalScroll)
        calls = []
        original_scroll_home = reader_scroll.scroll_home

        def record_scroll_home(*args, **kwargs):
            calls.append(kwargs.get("animate"))
            return original_scroll_home(*args, **kwargs)

        monkeypatch.setattr(reader_scroll, "scroll_home", record_scroll_home)

        await pilot.press("n")
        await pilot.pause()

        assert app.state.page_index == 1
        assert calls
        assert calls[-1] is False


async def test_tui_app_scrolls_to_current_search_match(monkeypatch):
    page = ["line {0}".format(index) for index in range(90)]
    page[80] = "line 80 target"
    state = TuiReaderState(
        page_lines=[page],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(80, 10)) as pilot:
        reader_scroll = app.query_one("#reader-scroll", VerticalScroll)
        scroll_calls = []
        home_calls = []

        def record_scroll_to(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        def record_scroll_home(*args, **kwargs):
            home_calls.append((args, kwargs))

        monkeypatch.setattr(reader_scroll, "scroll_to", record_scroll_to)
        monkeypatch.setattr(reader_scroll, "scroll_home", record_scroll_home)

        await pilot.press("down")
        await pilot.pause()

        focused_calls = [call for call in scroll_calls if call[1].get("force") is True]
        assert focused_calls
        assert any(call[1]["y"] >= 82 for call in focused_calls)
        assert all(call[1]["animate"] is False for call in focused_calls)
        assert not home_calls


async def test_tui_app_scrolls_to_end_for_bottom_search_match_on_next_page(monkeypatch):
    first = ["line {0}".format(index) for index in range(20)]
    second = ["line {0}".format(index) for index in range(90)]
    first[10] = "line 10 target"
    second[-1] = "line 89 target"
    state = TuiReaderState(
        page_lines=[first, second],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(80, 10)) as pilot:
        reader_scroll = app.query_one("#reader-scroll", VerticalScroll)
        end_calls = []
        scroll_calls = []

        def record_scroll_end(*args, **kwargs):
            end_calls.append((args, kwargs))

        def record_scroll_to(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        monkeypatch.setattr(reader_scroll, "scroll_end", record_scroll_end)
        monkeypatch.setattr(reader_scroll, "scroll_to", record_scroll_to)

        await pilot.press("up")
        await pilot.press("down")
        await pilot.pause()

        assert app.state.page_index == 1
        focused_calls = [call for call in scroll_calls if call[1].get("force") is True]
        assert focused_calls
        assert focused_calls[-1][1]["y"] >= 95
        assert all(call[1]["animate"] is False for call in focused_calls)
        assert end_calls
        assert all(call[1]["animate"] is False for call in end_calls)


async def test_tui_app_retries_search_match_scroll_after_refresh(monkeypatch):
    first = ["line {0}".format(index) for index in range(20)]
    second = ["line {0}".format(index) for index in range(90)]
    first[10] = "line 10 target"
    second[-1] = "line 89 target"
    state = TuiReaderState(
        page_lines=[first, second],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(80, 10)):
        reader_scroll = app.query_one("#reader-scroll", VerticalScroll)
        scroll_calls = []
        scheduled = []

        def record_scroll_to(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        def record_scroll_end(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        def record_after_refresh(callback, *args, **kwargs):
            scheduled.append(callback)

        monkeypatch.setattr(reader_scroll, "scroll_to", record_scroll_to)
        monkeypatch.setattr(reader_scroll, "scroll_end", record_scroll_end)
        monkeypatch.setattr(app, "call_after_refresh", record_after_refresh)

        app._schedule_reader_focus()

        assert scheduled
        scheduled.pop(0)()
        scheduled.pop(0)()
        scheduled.pop(0)()

        focused_calls = [
            call
            for call in scroll_calls
            if call[1].get("force") is True and "y" in call[1]
        ]
        end_calls = [call for call in scroll_calls if "y" not in call[1]]
        assert len(focused_calls) >= 3
        assert len(end_calls) >= 3
        assert all(call[1]["y"] >= 95 for call in focused_calls)
        assert all(call[1]["animate"] is False for call in scroll_calls)


async def test_tui_app_ignores_stale_search_scroll_retry(monkeypatch):
    first = ["line {0}".format(index) for index in range(20)]
    second = ["line {0}".format(index) for index in range(90)]
    first[10] = "line 10 target"
    second[-1] = "line 89 target"
    state = TuiReaderState(
        page_lines=[first, second],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    async with app.run_test(size=(80, 10)):
        reader_scroll = app.query_one("#reader-scroll", VerticalScroll)
        scroll_calls = []

        def record_scroll_to(*args, **kwargs):
            scroll_calls.append((args, kwargs))

        monkeypatch.setattr(reader_scroll, "scroll_to", record_scroll_to)

        stale_generation = app._scroll_focus_generation
        app._schedule_reader_focus()
        app._scroll_reader_focus(stale_generation, remaining_attempts=2)

        assert scroll_calls == []


def test_tui_search_scroll_target_uses_rendered_skin_line_offset():
    page = ["line {0}".format(index) for index in range(90)]
    page[80] = "line 80 target"
    state = TuiReaderState(
        page_lines=[page],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    assert app._search_scroll_target() == 82

    state.skin_name = "pipeline"
    assert app._search_scroll_target() == 78


def test_tui_search_scroll_target_handles_next_match_on_next_page():
    first = ["line {0}".format(index) for index in range(20)]
    second = ["line {0}".format(index) for index in range(90)]
    first[10] = "line 10 target"
    second[80] = "line 80 target"
    state = TuiReaderState(
        page_lines=[first, second],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    assert state.page_index == 1
    assert app._search_scroll_target() == 82


def test_tui_search_scroll_target_uses_end_for_last_rendered_match():
    page = ["line {0}".format(index) for index in range(90)]
    page[-1] = "line 89 target"
    state = TuiReaderState(
        page_lines=[page],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    assert app._search_scroll_target() == 95
    assert app._search_scroll_should_end() is True


def test_tui_search_scroll_target_does_not_use_end_for_middle_match():
    page = ["line {0}".format(index) for index in range(90)]
    page[80] = "line 80 target"
    state = TuiReaderState(
        page_lines=[page],
        title="demo",
        skin_name="inspect",
        no_color=True,
    )
    state.search("target")
    app = WorkframeTuiApp(state)

    assert app._search_scroll_target() == 82
    assert app._search_scroll_should_end() is False
