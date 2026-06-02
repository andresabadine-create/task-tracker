"""Desktop notifications.

On Windows this raises a native toast via PowerShell (no extra installs).
Anywhere else — or if the native call can't launch — it falls back to a
small in-app pop-up so the user still sees something.
"""
from __future__ import annotations

import base64
import subprocess
import sys
import tkinter as tk

# PowerShell toast using the built-in WinRT API. __TITLE__/__MESSAGE__ are
# substituted (not f-string) so the GUID braces below stay literal. Binding to
# the PowerShell shortcut's AppUserModelID makes the toast render reliably.
_PS_TEMPLATE = r"""
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$texts = $xml.GetElementsByTagName('text')
$texts.Item(0).AppendChild($xml.CreateTextNode('__TITLE__')) | Out-Null
$texts.Item(1).AppendChild($xml.CreateTextNode('__MESSAGE__')) | Out-Null
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
$appId = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId).Show($toast)
"""


def _windows_toast(title: str, message: str) -> bool:
    """Fire a native Windows toast. Returns True if PowerShell was launched."""
    script = (
        _PS_TEMPLATE
        .replace("__TITLE__", title.replace("'", "''"))
        .replace("__MESSAGE__", message.replace("'", "''"))
    )
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    try:
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-NonInteractive",
             "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except OSError:
        return False


def _tk_toast(root: tk.Misc, title: str, message: str) -> None:
    """A borderless pop-up in the bottom-right corner that self-dismisses."""
    try:
        top = tk.Toplevel(root)
    except tk.TclError:
        return
    top.overrideredirect(True)
    top.attributes("-topmost", True)

    frame = tk.Frame(top, bg="#1f2937", padx=16, pady=12)
    frame.pack(fill="both", expand=True)
    tk.Label(frame, text=title, bg="#1f2937", fg="white",
             font=("", 10, "bold"), anchor="w", justify="left").pack(fill="x")
    tk.Label(frame, text=message, bg="#1f2937", fg="#d1d5db",
             font=("", 9), anchor="w", justify="left", wraplength=280).pack(fill="x")

    top.update_idletasks()
    w, h = top.winfo_width(), top.winfo_height()
    x = top.winfo_screenwidth() - w - 20
    y = top.winfo_screenheight() - h - 60
    top.geometry(f"+{x}+{y}")
    top.after(6000, top.destroy)


def notify(title: str, message: str, tk_root: tk.Misc | None = None) -> None:
    """Show a desktop notification, preferring the native OS toast."""
    if sys.platform.startswith("win") and _windows_toast(title, message):
        return
    if tk_root is not None:
        _tk_toast(tk_root, title, message)
