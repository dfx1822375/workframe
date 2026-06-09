from workframe.skins import render_inspect, render_pipeline, render_review, render_skin


def strip_ansi(text):
    cleaned = text
    while "\033[" in cleaned:
        start = cleaned.find("\033[")
        end = cleaned.find("m", start)
        if end == -1:
            break
        cleaned = cleaned[:start] + cleaned[end + 1:]
    return cleaned


def test_render_inspect_adds_line_numbers():
    lines = [strip_ansi(line) for line in render_inspect(["Heading", "alpha beta"])]
    assert lines[0].startswith("0001 ")
    assert lines[1].startswith("0002 ")


def test_render_inspect_builds_code_like_frame():
    lines = [strip_ansi(line) for line in render_inspect(["部署说明", "alpha beta", "", "gamma delta"])]
    assert "module" in lines[0]
    assert any("/*" in line for line in lines)
    assert any("*/" in line for line in lines)
    assert lines[-1].endswith("}")


def test_render_inspect_contains_ansi_color_codes():
    lines = render_inspect(["Heading", "alpha beta"])
    assert "\033[" in lines[0]


def test_render_pipeline_looks_like_runtime_logs():
    lines = render_pipeline(["部署说明", "alpha beta"])
    assert "INFO" in lines[0] or "DEBUG" in lines[0]
    assert "reader.pipeline" in lines[0]
    assert "message=" in lines[1]


def test_render_review_looks_like_diff_output():
    lines = render_review(["部署说明", "alpha beta"])
    assert "--- a/" in lines[0]
    assert "+++ b/" in lines[1]
    assert "@@ section:" in lines[2]


def test_render_skin_dispatches_pipeline():
    lines = render_skin(["部署说明", "alpha beta"], "pipeline")
    assert "reader.pipeline" in lines[0]
