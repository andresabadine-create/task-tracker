"""Task Tracker — a Tkinter desktop GUI with live countdowns.

Run with:  python app.py
"""
from __future__ import annotations

import calendar
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from models import Task, format_countdown
from notifier import notify
from storage import load_tasks, next_id, save_tasks

# Palette.
ACCENT = "#2563eb"         # primary blue
ACCENT_DARK = "#1d4ed8"
COLOR_OK = "#1a7f37"       # green  — comfortably in the future
COLOR_URGENT = "#b35900"   # orange — due within URGENT_THRESHOLD
COLOR_EXPIRED = "#cf222e"  # red    — past the due time
URGENT_THRESHOLD = timedelta(hours=1)


def accent_button(parent: tk.Misc, text: str, command) -> tk.Button:
    """A filled accent button (tk.Button so we control the colors)."""
    return tk.Button(
        parent, text=text, command=command,
        bg=ACCENT, fg="white", activebackground=ACCENT_DARK, activeforeground="white",
        relief="flat", bd=0, padx=14, pady=5, cursor="hand2", font=("", 10, "bold"),
    )


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Return (year, month) moved by ``delta`` months."""
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


class CalendarPicker(ttk.Frame):
    """A clickable month calendar. Read the chosen day via ``selected_date``."""

    WEEKDAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]

    def __init__(self, parent: tk.Misc, initial: datetime):
        super().__init__(parent)
        self._selected: date = initial.date()
        self._view_year = self._selected.year
        self._view_month = self._selected.month

        head = ttk.Frame(self)
        head.pack(fill="x", pady=(0, 4))
        tk.Button(head, text="‹", command=self._prev_month, width=3,
                  relief="flat", bd=0, bg="white", activebackground="#eee",
                  cursor="hand2", font=("", 12)).pack(side="left")
        self._title_var = tk.StringVar()
        ttk.Label(head, textvariable=self._title_var, anchor="center",
                  font=("", 11, "bold")).pack(side="left", expand=True, fill="x")
        tk.Button(head, text="›", command=self._next_month, width=3,
                  relief="flat", bd=0, bg="white", activebackground="#eee",
                  cursor="hand2", font=("", 12)).pack(side="left")

        self._grid = ttk.Frame(self)
        self._grid.pack()
        self._render_month()

    def _render_month(self) -> None:
        for child in self._grid.winfo_children():
            child.destroy()
        self._title_var.set(f"{calendar.month_name[self._view_month]} {self._view_year}")

        for col, name in enumerate(self.WEEKDAYS):
            ttk.Label(self._grid, text=name, width=4, anchor="center",
                      foreground="#999").grid(row=0, column=col, padx=1, pady=(0, 2))

        today = date.today()
        weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(
            self._view_year, self._view_month
        )
        for r, week in enumerate(weeks, start=1):
            for c, day in enumerate(week):
                if day == 0:
                    continue
                d = date(self._view_year, self._view_month, day)
                btn = tk.Button(self._grid, text=str(day), width=4, bd=0,
                                relief="flat", cursor="hand2",
                                command=lambda dd=d: self._select(dd))
                if d == self._selected:
                    btn.configure(bg=ACCENT, fg="white",
                                  activebackground=ACCENT, activeforeground="white")
                elif d == today:
                    btn.configure(bg="#e6f0ff", activebackground="#d6e6ff")
                else:
                    btn.configure(bg="white", activebackground="#f0f0f0")
                btn.grid(row=r, column=c, padx=1, pady=1)

    def _select(self, d: date) -> None:
        self._selected = d
        self._render_month()

    def _prev_month(self) -> None:
        self._view_year, self._view_month = _shift_month(self._view_year, self._view_month, -1)
        self._render_month()

    def _next_month(self) -> None:
        self._view_year, self._view_month = _shift_month(self._view_year, self._view_month, +1)
        self._render_month()

    @property
    def selected_date(self) -> date:
        return self._selected


class TaskDialog(tk.Toplevel):
    """Modal dialog for adding or editing a task.

    After it closes, ``self.result`` is either ``None`` (cancelled) or a
    ``(title, due_datetime, notes)`` tuple.
    """

    def __init__(self, parent: tk.Misc, heading: str = "Add Task", task: Task | None = None):
        super().__init__(parent)
        self.title(heading)
        self.resizable(False, False)
        self.configure(bg="white")
        self.result: tuple[str, datetime, str] | None = None

        default_due = task.due if task else (datetime.now() + timedelta(hours=1))
        self.title_var = tk.StringVar(value=task.title if task else "")
        self.notes_var = tk.StringVar(value=task.notes if task else "")
        self.hour = tk.IntVar(value=default_due.hour)
        self.minute = tk.IntVar(value=default_due.minute)

        frm = ttk.Frame(self, padding=18)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Title", foreground="#555").pack(anchor="w")
        title_entry = ttk.Entry(frm, textvariable=self.title_var, font=("", 11))
        title_entry.pack(fill="x", pady=(2, 12))

        ttk.Label(frm, text="Notes (optional)", foreground="#555").pack(anchor="w")
        ttk.Entry(frm, textvariable=self.notes_var).pack(fill="x", pady=(2, 12))

        ttk.Label(frm, text="Due date", foreground="#555").pack(anchor="w", pady=(0, 2))
        self.calendar = CalendarPicker(frm, default_due)
        self.calendar.pack()

        timerow = ttk.Frame(frm)
        timerow.pack(anchor="w", pady=(12, 0))
        ttk.Label(timerow, text="Time", foreground="#555").pack(side="left", padx=(0, 10))
        ttk.Spinbox(timerow, from_=0, to=23, width=4, textvariable=self.hour,
                    wrap=True, format="%02.0f").pack(side="left")
        ttk.Label(timerow, text=":", font=("", 12, "bold")).pack(side="left", padx=3)
        ttk.Spinbox(timerow, from_=0, to=59, width=4, textvariable=self.minute,
                    wrap=True, format="%02.0f").pack(side="left")

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(18, 0))
        accent_button(btns, "Save", self._on_save).pack(side="right")
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="right", padx=(0, 8))

        # Modal behaviour + keyboard shortcuts.
        title_entry.focus_set()
        self.bind("<Return>", lambda _e: self._on_save())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.transient(parent)
        self._center_on(parent)
        self.grab_set()
        self.wait_window(self)

    def _center_on(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        try:
            px, py = parent.winfo_rootx(), parent.winfo_rooty()
            pw, ph = parent.winfo_width(), parent.winfo_height()
            w, h = self.winfo_width(), self.winfo_height()
            self.geometry(f"+{px + (pw - w) // 2}+{py + (ph - h) // 3}")
        except tk.TclError:
            pass

    def _on_save(self) -> None:
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("Missing title", "Please enter a title.", parent=self)
            return
        d = self.calendar.selected_date
        try:
            due = datetime(d.year, d.month, d.day, self.hour.get(), self.minute.get())
        except (ValueError, tk.TclError) as exc:
            messagebox.showerror("Invalid time", f"That time is not valid:\n{exc}", parent=self)
            return
        self.result = (title, due, self.notes_var.get().strip())
        self.destroy()


class TaskTrackerApp(tk.Tk):
    """Main window: header with Add button + a scrollable list of task cards."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Task Tracker")
        self.geometry("560x640")
        self.minsize(460, 400)

        self.tasks: list[Task] = load_tasks()
        # (task, countdown_label) pairs so the timer can update text in place.
        self._rows: list[tuple[Task, ttk.Label]] = []
        # Tasks already past due when we launched start "notified" so we don't
        # blast a toast for every overdue task on every startup.
        self._notified: set[int] = {t.id for t in self.tasks if t.due <= datetime.now()}

        self._build_header()
        self._build_list()
        self._render_tasks()
        self._tick()  # start the live countdown loop

    # ---- layout ----
    def _build_header(self) -> None:
        header = ttk.Frame(self, padding=(12, 12, 12, 6))
        header.pack(fill="x")
        ttk.Label(header, text="Task Tracker", font=("", 16, "bold")).pack(side="left")
        accent_button(header, "+ Add Task", self._add_task).pack(side="right")

    def _build_list(self) -> None:
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.list_frame = ttk.Frame(self.canvas)
        self._window_id = self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")

        # Keep the scrollregion and inner width in sync with content/canvas size.
        self.list_frame.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._window_id, width=e.width),
        )
        # Mousewheel only while the pointer is over the list.
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_mousewheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # ---- rendering ----
    def _render_tasks(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        self._rows.clear()

        if not self.tasks:
            ttk.Label(
                self.list_frame,
                text='No tasks yet. Click "+ Add Task" to create one.',
                foreground="#666",
            ).pack(pady=30)
            return

        for task in sorted(self.tasks, key=lambda t: t.due):  # soonest / overdue first
            self._render_card(task)
        self._update_countdowns()

    def _render_card(self, task: Task) -> None:
        card = ttk.Frame(self.list_frame, relief="solid", borderwidth=1, padding=10)
        card.pack(fill="x", pady=4)

        top = ttk.Frame(card)
        top.pack(fill="x")
        ttk.Label(top, text=task.title, font=("", 11, "bold")).pack(side="left")

        btns = ttk.Frame(top)
        btns.pack(side="right")
        ttk.Button(btns, text="Edit", width=6,
                   command=lambda t=task: self._edit_task(t)).pack(side="left", padx=(0, 4))
        ttk.Button(btns, text="Delete", width=7,
                   command=lambda t=task: self._delete_task(t)).pack(side="left")

        if task.notes:
            ttk.Label(card, text=task.notes, foreground="#555",
                      wraplength=440, justify="left").pack(anchor="w", pady=(2, 0))

        ttk.Label(card, text="due " + task.due.strftime("%Y-%m-%d %H:%M"),
                  foreground="#444").pack(anchor="w", pady=(4, 0))

        countdown = ttk.Label(card, font=("", 10, "bold"))
        countdown.pack(anchor="w", pady=(2, 0))
        self._rows.append((task, countdown))

    def _update_countdowns(self) -> None:
        now = datetime.now()
        for task, label in self._rows:
            text, expired = format_countdown(task.due, now)
            if expired:
                color = COLOR_EXPIRED
                if task.id not in self._notified:
                    self._notified.add(task.id)
                    notify("Task expired", f'“{task.title}” is now due.', tk_root=self)
            else:
                self._notified.discard(task.id)  # re-arm if edited into the future
                color = COLOR_URGENT if task.due - now <= URGENT_THRESHOLD else COLOR_OK
            label.configure(text=text, foreground=color)

    def _tick(self) -> None:
        """Refresh every countdown once per second so they track real time."""
        if self._rows:
            self._update_countdowns()
        self.after(1000, self._tick)

    # ---- actions ----
    def _add_task(self) -> None:
        dialog = TaskDialog(self, "Add Task")
        if dialog.result:
            title, due, notes = dialog.result
            self.tasks.append(Task(id=next_id(self.tasks), title=title, due=due, notes=notes))
            self._persist_and_render()

    def _edit_task(self, task: Task) -> None:
        dialog = TaskDialog(self, "Edit Task", task=task)
        if dialog.result:
            task.title, task.due, task.notes = dialog.result
            self._persist_and_render()

    def _delete_task(self, task: Task) -> None:
        if messagebox.askyesno("Delete task", f'Delete "{task.title}"?', parent=self):
            self.tasks = [t for t in self.tasks if t.id != task.id]
            self._persist_and_render()

    def _persist_and_render(self) -> None:
        save_tasks(self.tasks)
        self._notified &= {t.id for t in self.tasks}  # drop ids of removed tasks
        self._render_tasks()


def main() -> None:
    TaskTrackerApp().mainloop()


if __name__ == "__main__":
    main()
