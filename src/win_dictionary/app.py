"""Tray app wiring: right-click hook -> selection -> popup -> dictionary."""

from __future__ import annotations

import sys
import threading

from PySide6.QtCore import QObject, QPoint, Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .dictionary import Dictionary, DictionaryError, clean_selection
from .popup import Popup
from .selection import SelectionReader, default_reader


class Bridge(QObject):
    """Thread-safe hand-off from background threads to the Qt main thread."""

    chip = Signal(str, QPoint)
    result = Signal(str, object)  # term, list[Entry]
    error = Signal(str)
    outside_click = Signal(QPoint)


def make_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#2f6fed"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(2, 2, 60, 60, 12, 12)
    p.setPen(QColor("white"))
    p.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "Aa")
    p.end()
    return QIcon(pm)


class App:
    def __init__(self, reader: SelectionReader, dictionary: Dictionary) -> None:
        self.qt = QApplication.instance() or QApplication(sys.argv)
        self.qt.setQuitOnLastWindowClosed(False)
        self.reader, self.dictionary = reader, dictionary
        self.enabled = True
        self.bridge = Bridge()
        self.popup = Popup()

        self.bridge.chip.connect(self.popup.show_chip)
        self.bridge.result.connect(self.popup.show_entries)
        self.bridge.error.connect(lambda m: self.popup.show_message(f"<p>{m}</p>"))
        self.bridge.outside_click.connect(self._on_outside_click)
        self.popup.lookup_requested.connect(self._lookup)

        self._setup_tray()

    # -- tray --------------------------------------------------------------
    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(make_icon())
        self.tray.setToolTip("Win Dictionary")
        menu = QMenu()
        toggle = QAction("Enabled", checkable=True, checked=True)
        toggle.toggled.connect(lambda v: setattr(self, "enabled", v))
        quit_ = QAction("Quit")
        quit_.triggered.connect(self.qt.quit)
        menu.addActions([toggle, quit_])
        self.menu = menu  # keep a reference
        self.tray.setContextMenu(menu)
        self.tray.show()

    # -- mouse events (called from the pynput thread) ---------------------
    def on_right_press(self, x: int, y: int) -> None:
        if not self.enabled or self.popup.contains_global(QPoint(x, y)):
            return
        threading.Thread(target=self._detect_selection, args=(x, y), daemon=True).start()

    def on_left_press(self, x: int, y: int) -> None:
        self.bridge.outside_click.emit(QPoint(x, y))

    def _detect_selection(self, x: int, y: int) -> None:
        raw = self.reader.read()
        term = clean_selection(raw) if raw else None
        if term:
            self.bridge.chip.emit(term, QPoint(x, y))

    # -- main-thread handlers ---------------------------------------------
    def _on_outside_click(self, pos: QPoint) -> None:
        if self.popup.isVisible() and not self.popup.contains_global(pos):
            self.popup.hide()

    def _lookup(self, term: str) -> None:
        self.popup.show_loading()

        def work() -> None:
            try:
                self.bridge.result.emit(term, self.dictionary.lookup(term))
            except DictionaryError as exc:
                self.bridge.error.emit(str(exc))

        threading.Thread(target=work, daemon=True).start()

    def run(self) -> int:
        return self.qt.exec()


def main() -> None:
    from pynput import mouse

    app = App(default_reader(), Dictionary())

    def on_click(x: int, y: int, button: mouse.Button, pressed: bool) -> None:
        if not pressed:
            return
        if button is mouse.Button.right:
            app.on_right_press(x, y)
        elif button is mouse.Button.left:
            app.on_left_press(x, y)

    listener = mouse.Listener(on_click=on_click)
    listener.start()
    code = app.run()
    listener.stop()
    sys.exit(code)


if __name__ == "__main__":
    main()
