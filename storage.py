"""JSON persistence for tasks. Tasks live in tasks.json next to this file."""
from __future__ import annotations

import json
from pathlib import Path

from models import Task

DATA_FILE = Path(__file__).resolve().parent / "tasks.json"


def load_tasks(path: Path = DATA_FILE) -> list[Task]:
    """Load tasks from disk. Returns an empty list if the file is missing
    or unreadable, and skips any individual entries that are malformed."""
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    tasks: list[Task] = []
    for item in raw:
        try:
            tasks.append(Task.from_dict(item))
        except (KeyError, ValueError, TypeError):
            continue  # ignore corrupt rows rather than crashing
    return tasks


def save_tasks(tasks: list[Task], path: Path = DATA_FILE) -> None:
    """Write all tasks to disk as pretty-printed JSON."""
    data = [t.to_dict() for t in tasks]
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def next_id(tasks: list[Task]) -> int:
    """Return the next free id (max existing id + 1, or 1 if empty)."""
    return max((t.id for t in tasks), default=0) + 1
