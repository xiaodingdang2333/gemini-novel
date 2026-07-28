from __future__ import annotations

import fcntl
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, TextIO


class LockBusyError(RuntimeError):
    pass


@contextmanager
def exclusive_lock(path: Path, *, blocking: bool = False) -> Iterator[TextIO]:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+", encoding="utf-8")
    flags = fcntl.LOCK_EX
    if not blocking:
        flags |= fcntl.LOCK_NB
    try:
        try:
            fcntl.flock(handle.fileno(), flags)
        except BlockingIOError as exc:
            raise LockBusyError(f"LOCK_BUSY:{path}") from exc
        handle.seek(0)
        handle.truncate()
        handle.write("locked\n")
        handle.flush()
        yield handle
    finally:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def safe_project_lock_name(project_id: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in project_id)
    if not cleaned:
        raise ValueError("PROJECT_ID_CANNOT_FORM_LOCK_NAME")
    return cleaned + ".lock"
