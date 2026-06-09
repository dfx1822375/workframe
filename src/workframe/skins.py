from typing import List

from workframe.theme import (
    BOLD,
    DIM,
    FG_AMBER,
    FG_BLUE,
    FG_CYAN,
    FG_GREEN,
    FG_ORANGE,
    FG_PURPLE,
    FG_RED,
    FG_SLATE,
    FG_TEAL,
    FG_WHITE,
    paint,
)


def render_skin(lines: List[str], skin: str) -> List[str]:
    if skin == "inspect":
        return render_inspect(lines)
    if skin == "pipeline":
        return render_pipeline(lines)
    if skin == "review":
        return render_review(lines)
    raise ValueError("未知风格：{0}".format(skin))


def render_inspect(lines: List[str]) -> List[str]:
    rendered = []
    in_block = False

    for index, line in enumerate(lines, start=1):
        clean = line.strip()
        line_no = paint("{0:04d}".format(index), DIM, FG_SLATE)

        if not clean:
            if in_block:
                rendered.append("{0}  {1}".format(line_no, paint("*/", FG_GREEN)))
                in_block = False
            else:
                rendered.append("{0}  {1}".format(line_no, paint("//", FG_SLATE)))
            continue

        if index == 1:
            rendered.append(
                "{0}  {1} {2} {3}".format(
                    line_no,
                    paint("module", BOLD, FG_BLUE),
                    paint(_to_symbol_name(clean), BOLD, FG_CYAN),
                    paint("{", FG_AMBER),
                )
            )
            rendered.append(
                "{0}  {1} {2}".format(
                    paint("{0:04d}".format(index + 1), DIM, FG_SLATE),
                    paint("@owner", FG_PURPLE),
                    paint("workframe.runtime", FG_WHITE),
                )
            )
            continue

        if _looks_like_heading(clean):
            if in_block:
                rendered.append("{0}  {1}".format(line_no, paint("*/", FG_GREEN)))
                in_block = False
            rendered.append(
                "{0}  {1} {2}".format(
                    line_no,
                    paint("// region:", FG_AMBER),
                    paint(_to_region_name(clean), FG_WHITE),
                )
            )
            continue

        if not in_block:
            rendered.append(
                "{0}  {1} {2}".format(
                    line_no,
                    paint("/*", FG_GREEN),
                    paint(clean, FG_WHITE),
                )
            )
            in_block = True
        else:
            rendered.append(
                "{0}   {1} {2}".format(
                    line_no,
                    paint("*", FG_GREEN),
                    paint(clean, FG_WHITE),
                )
            )

    closing_line = len(rendered) + 1
    if in_block:
        rendered.append(
            "{0}  {1}".format(
                paint("{0:04d}".format(closing_line), DIM, FG_SLATE),
                paint("*/", FG_GREEN),
            )
        )
        closing_line += 1
    rendered.append(
        "{0}  {1}".format(
            paint("{0:04d}".format(closing_line), DIM, FG_SLATE),
            paint("}", FG_AMBER),
        )
    )
    return rendered


def render_pipeline(lines: List[str]) -> List[str]:
    rendered = []
    levels = ["INFO", "DEBUG", "TRACE", "WARN"]
    components = ["reader.pipeline", "build.runner", "task.graph", "artifact.scan"]
    action_words = ["hydrate", "resolve", "dispatch", "checkpoint"]

    for index, line in enumerate(lines, start=1):
        clean = line.strip()
        timestamp = paint("10:2{0}:4{1}.12{2}".format(index % 10, (index * 3) % 10, index % 7), DIM, FG_SLATE)
        level_name = levels[(index - 1) % len(levels)]
        level = paint(level_name, BOLD, _level_color(level_name))
        component = paint(components[(index - 1) % len(components)], FG_BLUE)
        worker = paint("[worker-{0}]".format((index % 4) + 1), FG_AMBER)
        prefix = "{0} {1} {2} {3}".format(timestamp, level, worker, component)

        if not clean:
            rendered.append("{0} {1}".format(prefix, paint("heartbeat checkpoint passed", FG_SLATE)))
            continue

        if index == 1 or _looks_like_heading(clean):
            rendered.append(
                "{0} {1} {2}".format(
                    prefix,
                    paint("stage=", FG_AMBER),
                    paint(_to_region_name(clean), FG_WHITE),
                )
            )
            continue

        rendered.append(
            "{0} {1} {2} {3}".format(
                prefix,
                paint("message=", FG_GREEN),
                paint(clean, FG_WHITE),
                paint("op={0}".format(action_words[index % len(action_words)]), FG_TEAL),
            )
        )

    return rendered


def render_review(lines: List[str]) -> List[str]:
    rendered = []
    file_name = "src/workframe/runtime/session_snapshot.txt"

    for index, line in enumerate(lines, start=1):
        clean = line.strip()
        line_no = paint("{0:04d}".format(index), DIM, FG_SLATE)

        if index == 1:
            rendered.append(paint("--- a/{0}".format(file_name), FG_RED))
            rendered.append(paint("+++ b/{0}".format(file_name), FG_GREEN))
            rendered.append(
                paint("@@ section: {0} @@".format(_to_region_name(clean)), BOLD, FG_AMBER)
            )
            rendered.append(paint("index 83c1af2..ab42de1 100644", FG_SLATE))
            continue

        if not clean:
            rendered.append("{0} {1}".format(line_no, paint(" context: unchanged", FG_SLATE)))
            continue

        if _looks_like_heading(clean):
            rendered.append(
                "{0} {1}".format(
                    line_no,
                    paint("+ review-note: {0}".format(_to_region_name(clean)), FG_GREEN),
                )
            )
            continue

        marker = "+" if index % 2 else "-"
        color = FG_GREEN if marker == "+" else FG_RED
        rendered.append(
            "{0} {1}".format(
                line_no,
                paint("{0} {1}".format(marker, clean), color),
            )
        )

    return rendered


def _looks_like_heading(line: str) -> bool:
    if len(line) <= 24 and " " not in line:
        return True
    if line.endswith(":") and len(line) <= 40:
        return True
    return False


def _to_symbol_name(text: str) -> str:
    tokens = [item for item in _sanitize_tokens(text) if item]
    if not tokens:
        return "workframe_input"
    return "_".join(tokens[:4]).lower()


def _to_region_name(text: str) -> str:
    tokens = [item for item in _sanitize_tokens(text) if item]
    if not tokens:
        return "section"
    return " ".join(tokens[:6])


def _sanitize_tokens(text: str) -> List[str]:
    normalized = []
    current = []

    for char in text:
        if char.isalnum():
            current.append(char)
            continue
        if current:
            normalized.append("".join(current))
            current = []

    if current:
        normalized.append("".join(current))

    return normalized


def _level_color(level: str) -> str:
    if level == "INFO":
        return FG_CYAN
    if level == "DEBUG":
        return FG_BLUE
    if level == "TRACE":
        return FG_GREEN
    if level == "WARN":
        return FG_ORANGE
    return FG_WHITE
