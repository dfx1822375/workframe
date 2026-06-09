from pathlib import Path


SUPPORTED_FORMATS = {"txt", "epub", "pdf"}


def detect_format(path: Path) -> str:
    suffix = path.suffix.lower().lstrip(".")
    if suffix in SUPPORTED_FORMATS:
        return suffix
    raise ValueError("Unsupported file type: {0}".format(path.suffix or "<none>"))
