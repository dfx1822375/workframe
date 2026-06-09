from rich.text import Text

from workframe.tui_skins import render_tui_skin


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


def test_render_tui_inspect_returns_rich_code_frame():
    rendered = render_tui_skin(["Heading", "alpha beta"], "inspect")

    assert isinstance(rendered, Text)
    assert rendered.spans
    assert "module" in rendered.plain
    assert "trace_id" in rendered.plain
    assert "checkpoint=" in rendered.plain
    assert "0001" in rendered.plain
    assert "alpha beta" in rendered.plain


def test_render_tui_pipeline_returns_rich_runtime_log():
    rendered = render_tui_skin(["部署说明", "alpha beta"], "pipeline")

    assert isinstance(rendered, Text)
    assert rendered.no_wrap is True
    assert rendered.spans
    assert "reader.pipeline" in rendered.plain
    assert "[worker-" in rendered.plain
    assert "message=" in rendered.plain
    assert "task=WF-" in rendered.plain
    assert "elapsed=" in rendered.plain
    assert "code=" in rendered.plain
    assert "run_id=" in rendered.plain
    assert "queue=" in rendered.plain


def test_render_tui_review_returns_rich_diff_view():
    rendered = render_tui_skin(["部署说明", "alpha beta"], "review")

    assert isinstance(rendered, Text)
    assert rendered.spans
    assert "--- a/" in rendered.plain
    assert "+++ b/" in rendered.plain
    assert "@@ section:" in rendered.plain
    assert "reviewer=" in rendered.plain
    assert "risk=" in rendered.plain
    assert "Reviewed-by:" in rendered.plain
    assert "review_note" in rendered.plain


def test_render_tui_review_highlights_current_match_inside_review_note():
    rendered = render_tui_skin(
        ["heading", "富爸爸点点头说 就这么简单"],
        "review",
        search_term="就这么简单",
        current_match={"page_index": 0, "line_index": 1, "column": 8},
    )

    assert "+ review_note = '" in rendered.plain
    assert ">就这么简单<" in rendered.plain
    highlighted = [
        span
        for span in rendered.spans
        if is_current_search_highlight(span.style)
    ]
    assert highlighted


def test_render_tui_skin_rejects_unknown_skin():
    try:
        render_tui_skin(["alpha"], "unknown")
    except ValueError as exc:
        assert "unknown skin" in str(exc)
    else:
        raise AssertionError("render_tui_skin should reject unknown skins")


def test_render_tui_pipeline_highlights_current_search_match():
    rendered = render_tui_skin(
        ["alpha target", "beta target"],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": 5},
    )

    assert "target" in rendered.plain
    highlighted = [
        span
        for span in rendered.spans
        if is_current_search_highlight(span.style)
    ]
    assert highlighted
    assert any(is_current_search_highlight(span.style) for span in highlighted)


def test_render_tui_pipeline_uses_high_contrast_highlight_on_white_message_text():
    rendered = render_tui_skin(
        ["heading", "white target message"],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": 6},
    )

    highlighted = [
        span
        for span in rendered.spans
        if is_current_search_highlight(span.style)
    ]
    assert highlighted
    assert any(is_current_search_highlight(span.style) for span in highlighted)


def test_render_tui_skin_uses_yellow_background_for_current_match():
    rendered = render_tui_skin(
        ["heading", "white target message"],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": 6},
    )

    highlighted = [
        span
        for span in rendered.spans
        if is_current_search_highlight(span.style)
    ]

    assert highlighted
    assert any("bright_yellow" in str(span.style) for span in highlighted)


def test_render_tui_pipeline_marks_current_search_match_with_visible_boundaries():
    rendered = render_tui_skin(
        ["heading", "white target message"],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": 6},
    )

    assert ">target<" in rendered.plain


def test_render_tui_pipeline_places_current_match_in_in_place_focus_line():
    rendered = render_tui_skin(
        ["heading", "white target message"],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": 6},
    )

    lines = rendered.plain.splitlines()

    assert "focus=1" not in lines[0]
    assert "focus=1" in lines[1]
    assert ">target<" in lines[1]


def test_render_tui_pipeline_keeps_current_match_visible_on_long_lines():
    long_line = "prefix " + ("very long context " * 8) + "target tail"
    rendered = render_tui_skin(
        ["heading", long_line],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": long_line.index("target")},
    )

    matched_line = [line for line in rendered.plain.splitlines() if ">target<" in line][0]

    assert "focus=1" in matched_line
    assert matched_line.index(">target<") < 72


def test_render_tui_pipeline_highlights_current_match_with_leading_indentation():
    raw_line = "    indented target message"
    rendered = render_tui_skin(
        ["heading", raw_line],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": raw_line.index("target")},
    )

    assert ">target<" in rendered.plain
    highlighted = [
        span
        for span in rendered.spans
        if is_current_search_highlight(span.style)
    ]
    assert highlighted


def test_render_tui_skin_adds_search_bottom_buffer():
    rendered = render_tui_skin(
        ["heading", "tail target"],
        "pipeline",
        search_term="target",
        current_match={"page_index": 0, "line_index": 1, "column": 5},
    )

    assert rendered.plain.endswith("\n\n")
