"""Atomic, locked journal of previous layout states.

The journal is the heart of "Deshaz todo": every change records the state
that was active *before* it, so undoing is always possible and exact.
"""

from __future__ import annotations

import fcntl
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .models import LayoutSnapshot

JOURNAL_VERSION = 1
MAX_ENTRIES = 30


def state_dir() -> Path:
    return Path(os.environ.get("HYPRSYNC_STATE_DIR", Path.home() / ".local/state/hyprsync"))


def journal_path() -> Path:
    return state_dir() / "journal.json"


def read() -> list[LayoutSnapshot]:
    path = journal_path()
    if not path.exists():
        return []
    try:
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    entries = data.get("entries", [])
    if not isinstance(entries, list):
        return []
    return [LayoutSnapshot.from_dict(e) for e in entries if isinstance(e, dict)]


def write(entries: list[LayoutSnapshot]) -> None:
    directory = state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = journal_path()
    lock = directory / ".lock"

    with lock.open("a+") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        payload = {
            "version": JOURNAL_VERSION,
            "entries": [e.to_dict() for e in entries[-MAX_ENTRIES:]],
        }
        fd, tmp_name = tempfile.mkstemp(prefix=".journal-", dir=str(directory))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp:
                json.dump(payload, tmp, ensure_ascii=False, indent=2)
                tmp.write("\n")
            os.replace(tmp_name, path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def push(snapshot: LayoutSnapshot) -> None:
    entries = read()
    entries.append(snapshot)
    write(entries)


def pop() -> LayoutSnapshot | None:
    entries = read()
    if not entries:
        return None
    snapshot = entries.pop()
    write(entries)
    return snapshot


def clear() -> None:
    path = journal_path()
    if path.exists():
        path.unlink()
