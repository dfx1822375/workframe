from pathlib import Path

from workframe.session import (
    build_document_key,
    get_document_session,
    load_session,
    save_session,
    set_document_session,
)


def test_save_and_load_session_round_trip(tmp_path):
    session_path = tmp_path / "session.json"
    payload = {"sample": {"page": 3}}

    save_session(session_path, payload)

    assert load_session(session_path) == payload


def test_build_document_key_is_stable_for_same_path():
    path = Path("E:/docs/sample.txt")
    assert build_document_key(path) == build_document_key(path)


def test_set_and_get_document_session():
    payload = {}
    updated = set_document_session(payload, "doc-key", {"page_index": 2})
    assert get_document_session(updated, "doc-key") == {"page_index": 2}
