from typing import Callable, List, Optional

from rich.text import Text

from workframe.skins import _looks_like_heading, _to_region_name, _to_symbol_name


CURRENT_MATCH_STYLE = "bold black on bright_yellow underline"


def render_tui_skin(
    lines: List[str],
    skin: str,
    search_term: str = "",
    current_match: Optional[dict] = None,
) -> Text:
    if skin == "inspect":
        return _with_search_bottom_buffer(
            render_tui_inspect(lines, search_term=search_term, current_match=current_match),
            search_term,
            current_match,
        )
    if skin == "pipeline":
        return _with_search_bottom_buffer(
            render_tui_pipeline(lines, search_term=search_term, current_match=current_match),
            search_term,
            current_match,
        )
    if skin == "review":
        return _with_search_bottom_buffer(
            render_tui_review(lines, search_term=search_term, current_match=current_match),
            search_term,
            current_match,
        )
    raise ValueError("unknown skin: {0}".format(skin))


def render_tui_inspect(
    lines: List[str],
    search_term: str = "",
    current_match: Optional[dict] = None,
) -> Text:
    output = Text()
    symbol = _to_symbol_name(lines[0].strip() if lines else "input")
    append_line = _line_appender(output)

    append_line("0001  ", "dim bright_black")
    output.append("from ", style="bright_black")
    output.append("workframe.runtime ", style="cyan")
    output.append("import ", style="bright_black")
    output.append("StageContext", style="bold cyan")
    output.append("\n")

    append_line("0002  ", "dim bright_black")
    output.append("class ", style="bright_blue")
    output.append("{0}Stage".format(symbol.title().replace("_", "")), style="bold cyan")
    output.append("(StageContext):", style="bright_blue")
    output.append("\n")

    append_line("0003  ", "dim bright_black")
    output.append('    module = "workframe.runtime"', style="green")
    output.append("  # trace_id=wf.reader.inspect", style="dim bright_black")
    output.append("\n")

    append_line("0004  ", "dim bright_black")
    output.append('    owner = "reader.pipeline"', style="green")
    output.append("  # checkpoint=active audit=clean", style="dim bright_black")
    output.append("\n")

    logical_line = 5
    for index, raw_line in enumerate(lines, start=1):
        clean = raw_line.strip()
        append_line("{0:04d}  ".format(logical_line), "dim bright_black")
        logical_line += 1

        if not clean:
            output.append("    # checkpoint: idle", style="dim bright_black")
            output.append("\n")
            continue

        if index == 1 or _looks_like_heading(clean):
            output.append("    def ", style="bright_blue")
            output.append(_to_symbol_name(clean), style="bold cyan")
            output.append("(self):", style="bright_blue")
            output.append("  # ", style="green")
            _append_search_text(output, clean, "white", search_term, current_match, index - 1, raw_line)
            output.append("\n")
            continue

        output.append("        # ", style="green")
        _append_search_text(output, clean, "white", search_term, current_match, index - 1, raw_line)
        output.append("\n")

    append_line("{0:04d}  ".format(logical_line), "dim bright_black")
    output.append("        return status.ok()", style="yellow")
    return output


def render_tui_pipeline(
    lines: List[str],
    search_term: str = "",
    current_match: Optional[dict] = None,
) -> Text:
    output = Text(no_wrap=True)
    append_line = _line_appender(output)
    levels = ["INFO", "DEBUG", "TRACE", "WARN"]
    components = ["reader.pipeline", "artifact.scan", "task.graph", "build.runner"]

    for index, raw_line in enumerate(lines, start=1):
        clean = raw_line.strip()
        level = levels[(index - 1) % len(levels)]
        component = components[(index - 1) % len(components)]
        is_current_line = bool(
            search_term
            and current_match
            and current_match.get("line_index") == index - 1
        )

        append_line(
            "10:2{0}:4{1}.12{2} ".format(index % 10, (index * 3) % 10, index % 7),
            "dim bright_black",
        )
        output.append("{0:<5}".format(level), style=_level_style(level))
        output.append(" ")
        if is_current_line:
            output.append("focus=1 ", style="bold yellow")
            output.append("task=WF-{0:04d} ".format(1000 + index), style="bright_black")
            output.append("message=", style="green")
        else:
            output.append("[worker-{0}]".format((index % 4) + 1), style="yellow")
            output.append(" ")
            output.append("{0:<16}".format(component), style="cyan")
            output.append(" ")
            output.append("task=WF-{0:04d} ".format(1000 + index), style="bright_black")
            output.append("run_id=R{0:03d} ".format(410 + (index % 23)), style="bright_black")
            output.append("queue=ops.{0} ".format(["ingest", "audit", "merge"][index % 3]), style="bright_black")
            output.append("elapsed={0}.{1:02d}s ".format(index // 3, (index * 17) % 100), style="bright_black")
            output.append("code={0} ".format(200 + (index % 5)), style="bright_black")

        if not clean:
            output.append("heartbeat=", style="green")
            output.append("checkpoint passed", style="dim white")
        elif is_current_line:
            _append_pipeline_text(output, clean, "white", search_term, current_match, index - 1, raw_line)
        elif index == 1 or _looks_like_heading(clean):
            output.append("stage=", style="yellow")
            _append_search_text(output, clean, "bold white", "", None, index - 1, raw_line)
            output.append(" status=", style="yellow")
            output.append("running", style="green")
        else:
            output.append("message=", style="green")
            _append_search_text(output, clean, "white", "", None, index - 1, raw_line)
            output.append(" op=", style="yellow")
            output.append(["hydrate", "resolve", "dispatch", "checkpoint"][index % 4], style="cyan")
            output.append(" progress={0}%".format(min(99, 42 + index)), style="bright_black")

        if index < len(lines):
            output.append("\n")

    return output


def render_tui_review(
    lines: List[str],
    search_term: str = "",
    current_match: Optional[dict] = None,
) -> Text:
    output = Text()
    append_line = _line_appender(output)
    title = _to_symbol_name(lines[0].strip() if lines else "session")
    file_name = "src/workframe/runtime/{0}.py".format(title)

    output.append("--- a/{0}\n".format(file_name), style="red")
    output.append("+++ b/{0}\n".format(file_name), style="green")
    output.append(
        "@@ section: {0} reviewer=wf-bot risk=low @@\n".format(
            _to_region_name(lines[0].strip() if lines else "session")
        ),
        style="bold yellow",
    )
    if lines:
        output.append("context ", style="dim bright_black")
        _append_search_text(output, lines[0].strip(), "white", search_term, current_match, 0, lines[0])
        output.append("\n")
    output.append(
        "index 83c1af2..ab42de1 100644 review_note=runtime-safe Reviewed-by: wf-bot\n",
        style="dim bright_black",
    )

    for index, raw_line in enumerate(lines[1:] or [""], start=1):
        clean = raw_line.strip()
        append_line("{0:04d} ".format(index), "dim bright_black")

        if not clean:
            output.append(" context: unchanged", style="dim bright_black")
        elif _looks_like_heading(clean):
            output.append("+ review_note = ", style="green")
            output.append("'", style="white")
            _append_search_text(output, clean, "white", search_term, current_match, index, raw_line)
            output.append("'", style="white")
        else:
            marker = "+" if index % 2 else "-"
            style = "green" if marker == "+" else "red"
            if marker == "+":
                output.append("+ review_note = ", style="green")
                output.append("'", style="white")
                _append_search_text(output, clean, "white", search_term, current_match, index, raw_line)
                output.append("'", style="white")
            else:
                output.append("{0} ".format(marker), style=style)
                _append_search_text(output, clean, style, search_term, current_match, index, raw_line)

        if index < len(lines[1:] or [""]):
            output.append("\n")

    return output


def _line_appender(output: Text) -> Callable[[str, str], None]:
    def append(text: str, style: str) -> None:
        output.append(text, style=style)

    return append


def _level_style(level: str) -> str:
    if level == "INFO":
        return "bold cyan"
    if level == "DEBUG":
        return "bold blue"
    if level == "TRACE":
        return "bold green"
    if level == "WARN":
        return "bold yellow"
    return "bold white"


def _append_search_text(
    output: Text,
    text: str,
    default_style: str,
    search_term: str,
    current_match: Optional[dict],
    line_index: int,
    raw_line: str,
) -> None:
    if not search_term:
        output.append(text, style=default_style)
        return

    term = search_term.lower()
    lowered = text.lower()
    start = 0
    leading_trim = len(raw_line) - len(raw_line.lstrip())
    current_start = None
    if current_match and current_match.get("line_index") == line_index:
        current_start = max(int(current_match.get("column", 0)) - leading_trim, 0)

    while True:
        found = lowered.find(term, start)
        if found == -1:
            output.append(text[start:], style=default_style)
            return
        if found > start:
            output.append(text[start:found], style=default_style)

        style = default_style
        if current_start is not None and found == current_start:
            style = CURRENT_MATCH_STYLE
            output.append(">", style=style)
            output.append(text[found : found + len(search_term)], style=style)
            output.append("<", style=style)
        else:
            output.append(text[found : found + len(search_term)], style=style)
        start = found + len(search_term)


def _append_pipeline_text(
    output: Text,
    text: str,
    default_style: str,
    search_term: str,
    current_match: Optional[dict],
    line_index: int,
    raw_line: str,
) -> None:
    if not search_term or not current_match or current_match.get("line_index") != line_index:
        _append_search_text(output, text, default_style, search_term, current_match, line_index, raw_line)
        return

    leading_trim = len(raw_line) - len(raw_line.lstrip())
    current_start = max(int(current_match.get("column", 0)) - leading_trim, 0)
    term_length = len(search_term)
    if text[current_start : current_start + term_length].lower() != search_term.lower():
        found = text.lower().find(search_term.lower())
        if found == -1:
            _append_search_text(output, text, default_style, search_term, current_match, line_index, raw_line)
            return
        current_start = found

    context_radius = 10
    context_start = max(current_start - context_radius, 0)
    context_end = min(current_start + term_length + context_radius, len(text))
    if context_start > 0:
        output.append("...", style=default_style)
    output.append(text[context_start:current_start], style=default_style)
    output.append(">", style=CURRENT_MATCH_STYLE)
    output.append(text[current_start : current_start + term_length], style=CURRENT_MATCH_STYLE)
    output.append("<", style=CURRENT_MATCH_STYLE)
    output.append(text[current_start + term_length : context_end], style=default_style)
    if context_end < len(text):
        output.append("...", style=default_style)


def _with_search_bottom_buffer(
    output: Text,
    search_term: str,
    current_match: Optional[dict],
) -> Text:
    if search_term and current_match:
        output.append("\n\n", style="dim bright_black")
    return output
