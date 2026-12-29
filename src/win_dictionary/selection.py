"""Read the currently selected text in whatever app has focus.

Windows has no universal "get selection" API, so we send Ctrl+C, read the
clipboard, then put the user's previous clipboard text back. Console windows
are skipped because Ctrl+C there means "interrupt the running process".
"""

from __future__ import annotations

import sys
import time
from typing import Protocol

# Window classes where Ctrl+C would interrupt a process instead of copying.
CONSOLE_CLASSES = frozenset(
    {"ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "mintty", "VirtualConsoleClass"}
)


class Platform(Protocol):
    def foreground_class(self) -> str: ...
    def clipboard_sequence(self) -> int: ...
    def get_clipboard(self) -> str: ...
    def set_clipboard(self, text: str) -> None: ...
    def send_copy(self) -> None: ...


class SelectionReader:
    def __init__(self, platform: Platform, timeout: float = 0.3, poll: float = 0.01) -> None:
        self._p = platform
        self._timeout = timeout
        self._poll = poll

    def read(self) -> str | None:
        if self._p.foreground_class() in CONSOLE_CLASSES:
            return None
        previous = self._p.get_clipboard()
        seq = self._p.clipboard_sequence()
        self._p.send_copy()
        deadline = time.monotonic() + self._timeout
        while time.monotonic() < deadline:
            if self._p.clipboard_sequence() != seq:
                text = self._p.get_clipboard()
                self._p.set_clipboard(previous)
                return text or None
            time.sleep(self._poll)
        return None  # nothing was selected, clipboard untouched


class WindowsPlatform:
    """Real implementation; only usable on Windows."""

    def __init__(self) -> None:
        import ctypes

        import pyperclip
        from pynput.keyboard import Controller, Key

        self._ctypes = ctypes
        self._user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        self._pyperclip = pyperclip
        self._kb = Controller()
        self._ctrl = Key.ctrl

    def foreground_class(self) -> str:
        buf = self._ctypes.create_unicode_buffer(256)
        self._user32.GetClassNameW(self._user32.GetForegroundWindow(), buf, 256)
        return buf.value

    def clipboard_sequence(self) -> int:
        return self._user32.GetClipboardSequenceNumber()

    def get_clipboard(self) -> str:
        return self._pyperclip.paste()

    def set_clipboard(self, text: str) -> None:
        self._pyperclip.copy(text)

    def send_copy(self) -> None:
        with self._kb.pressed(self._ctrl):
            self._kb.tap("c")


def default_reader() -> SelectionReader:
    if sys.platform != "win32":
        raise RuntimeError("win-dictionary only runs on Windows.")
    return SelectionReader(WindowsPlatform())
