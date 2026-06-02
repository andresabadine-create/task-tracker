# Task Tracker

A simple desktop task tracker built with Python + Tkinter. Add, edit, and
remove tasks, each with a due date/time and a **live countdown** that updates
every second against the real clock.

## Features

- **Add / Edit / Remove** tasks through a windowed GUI
- Each task has a **title**, optional **notes**, and a **due date & time**
- **Visual date picker** — click a day on a calendar, then set the time
  with a simple `HH : MM` selector
- Live countdown shown next to every task:
  - green — comfortably in the future (`1d 7h 25m left`)
  - orange — due within the next hour
  - red — overdue (`EXPIRED 1h 34m ago`)
- **Desktop notification** fires the moment a task reaches its due time
  (native Windows toast, with an in-app pop-up fallback)
- Tasks are sorted by due time (soonest / overdue first)
- Everything is saved automatically to `tasks.json` in this folder

## Requirements

- Python 3.10+ (uses `tkinter`, which ships with the standard CPython
  installer on Windows and macOS)

## Run

From this folder:

```bash
python app.py
```

## Files

| File         | Purpose                                            |
|--------------|----------------------------------------------------|
| `app.py`     | Tkinter GUI, calendar picker, and the main entry point |
| `models.py`  | `Task` data model and countdown formatting         |
| `storage.py` | Load/save tasks to `tasks.json`                    |
| `notifier.py`| Desktop notification when a task expires           |
| `tasks.json` | Your saved tasks (created automatically on first save) |
