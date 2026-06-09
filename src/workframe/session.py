import hashlib
import json
from pathlib import Path
from typing import Dict


def load_session(path: Path) -> Dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_session(path: Path, payload: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_document_key(path: Path) -> str:
    normalized = str(path.resolve()).encode("utf-8", errors="ignore")
    return hashlib.sha1(normalized).hexdigest()


def get_document_session(payload: Dict, document_key: str) -> Dict:
    return payload.get(document_key, {})


def set_document_session(payload: Dict, document_key: str, document_session: Dict) -> Dict:
    updated = dict(payload)
    updated[document_key] = document_session
    return updated
