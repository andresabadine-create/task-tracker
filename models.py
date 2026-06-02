"""Task data model and countdown formatting."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Task:
    """A single task with a title, due datetime, and optional notes."""

    id: int
    title: str
    due: datetime
    notes: str = ""

    def to_dict(self) -> dict:
        """Serialize to a JSON-friendly dict (datetime stored as ISO string)."""
        return {
            "id": self.id,
            "title": self.title,
            "due": self.due.isoformat(),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Rebuild a Task from its stored dict form."""
        return cls(
            id=int(data["id"]),
            title=data["title"],
            due=datetime.fromisoformat(data["due"]),
            notes=data.get("notes", ""),
        )


def format_countdown(due: datetime, now: datetime | None = None) -> tuple[str, bool]:
    """Return ``(human_readable_text, is_expired)`` comparing ``due`` to now.

    Examples: ``("1d 7h 25m left", False)`` or ``("EXPIRED 1h 34m ago", True)``.
    The unit depth adapts to how far away the due time is so short-term
    tasks tick down to the second.
    """
    now = now or datetime.now()
    total = int((due - now).total_seconds())
    expired = total < 0
    secs = abs(total)

    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)

    if days > 0:
        text = f"{days}d {hours}h {minutes}m"
    elif hours > 0:
        text = f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        text = f"{minutes}m {seconds}s"
    else:
        text = f"{seconds}s"

    return (f"EXPIRED {text} ago", True) if expired else (f"{text} left", False)
