import json
from pathlib import Path
from typing import List
from urllib.parse import unquote, urlparse

from workframe.source import SUPPORTED_FORMATS


def recent_store_path() -> Path:
    return Path.home() / ".workframe" / "recent.json"


def load_recent_files() -> List[str]:
    path = recent_store_path()
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(payload, list):
        return []
    return [item for item in payload if isinstance(item, str)]


def save_recent_files(items: List[str]) -> None:
    path = recent_store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def update_recent_file(path: Path) -> None:
    normalized = str(path.resolve())
    items = [item for item in load_recent_files() if item != normalized]
    items.insert(0, normalized)
    save_recent_files(items[:20])


def choose_start_file() -> Path:
    items = [Path(item) for item in load_recent_files()]
    items = [item for item in items if item.exists()]

    while True:
        _print_start_menu(items)
        raw = input("Choose an option: ").strip()
        if not raw:
            if items:
                return items[0]
            continue

        lowered = raw.lower()
        if lowered in ("q", "quit", "exit", "3"):
            raise RuntimeError("Startup canceled by user.")
        if lowered in ("2", "path", "manual"):
            manual = input("Enter file path: ").strip()
            if manual:
                path = _clean_input_path(manual)
                message = _validate_start_file(path)
                if message:
                    print(message)
                    continue
                return path
            continue
        if lowered in ("1", "recent"):
            if not items:
                print("Recent file list is empty.")
                continue
            choice = input("Enter recent file number: ").strip()
            if not choice:
                return items[0]
            if choice.isdigit():
                index = int(choice)
                if 1 <= index <= len(items):
                    return items[index - 1]
            print("Invalid recent file number.")
            continue
        if raw.isdigit() and items:
            index = int(raw)
            if 1 <= index <= len(items):
                return items[index - 1]
        elif raw:
            path = _clean_input_path(raw)
            message = _validate_start_file(path)
            if message:
                print(message)
                continue
            return path


def _print_start_menu(items: List[Path]) -> None:
    print("")
    print("Workframe Start Menu")
    print("==================")
    print("[1] Recent files")
    print("[2] Enter file path")
    print("[3] Exit")
    print("")
    if items:
        print("Recent files:")
        for index, item in enumerate(items[:10], start=1):
            print("  ({0}) {1}".format(index, item))
    else:
        print("Recent file list is empty.")
    print("", flush=True)


def _clean_input_path(raw: str) -> Path:
    token = _first_path_token(raw.strip())
    token = token.strip().strip('"').strip("'")
    if token.lower().startswith("file:"):
        token = _file_uri_to_path_text(token)
    return Path(token)


def _first_path_token(raw: str) -> str:
    if not raw:
        return raw

    quote = raw[0]
    if quote in ('"', "'"):
        end = raw.find(quote, 1)
        if end != -1:
            return raw[1:end]
        return raw[1:]

    for index, char in enumerate(raw):
        if char.isspace():
            return raw[:index]
    return raw


def _file_uri_to_path_text(raw: str) -> str:
    parsed = urlparse(raw)
    path_text = unquote(parsed.path)
    if parsed.netloc:
        path_text = "//{0}{1}".format(parsed.netloc, path_text)
    if len(path_text) >= 3 and path_text[0] == "/" and path_text[2] == ":":
        path_text = path_text[1:]
    return path_text


def _validate_start_file(path: Path) -> str:
    if not path.exists():
        return "File not found: {0}".format(path)
    if not path.is_file():
        return "Path is not a file: {0}".format(path)
    suffix = path.suffix.lower().lstrip(".")
    if suffix not in SUPPORTED_FORMATS:
        supported = ", ".join(".{0}".format(item) for item in sorted(SUPPORTED_FORMATS))
        return "Unsupported file type: {0}. Supported file types: {1}".format(
            path.suffix or "<none>",
            supported,
        )
    return ""
