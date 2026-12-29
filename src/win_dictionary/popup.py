"""Frameless popup: a small "Look Up" chip that expands into a definition card."""

from __future__ import annotations

from html import escape

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .dictionary import Entry

STYLE = """
#card { background: #ffffff; border: 1px solid #c9ccd1; border-radius: 8px; }
QPushButton { background: #2f6fed; color: white; border: none; border-radius: 6px;
              padding: 6px 12px; font-size: 13px; }
QPushButton:hover { background: #1f5bd0; }
QLabel { color: #1d1f23; font-size: 13px; }
QScrollArea { border: none; background: transparent; }
"""


def render_entries(term: str, entries: list[Entry]) -> str:
    parts = []
    for i, entry in enumerate(entries[:2]):
        phon = f" <span style='color:#6b7280'>{escape(entry.phonetic)}</span>" if entry.phonetic else ""
        parts.append(f"<h3 style='margin:0'>{escape(entry.word or term)}{phon}</h3>")
        for m in entry.meanings[:3]:
            parts.append(f"<p style='margin:8px 0 2px'><i>{escape(m.part_of_speech)}</i></p><ol style='margin:0'>")
            for d in m.definitions[:3]:
                ex = f"<br><span style='color:#6b7280'>“{escape(d.example)}”</span>" if d.example else ""
                parts.append(f"<li>{escape(d.text)}{ex}</li>")
            parts.append("</ol>")
            if m.synonyms:
                parts.append(f"<p style='color:#6b7280;margin:2px 0'>Synonyms: {escape(', '.join(m.synonyms))}</p>")
    return "".join(parts)


class Popup(QWidget):
    lookup_requested = Signal(str)

    CHIP_TIMEOUT_MS = 4000

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self._term = ""

        self._card = QWidget(self)
        self._card.setObjectName("card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._card)
        self._layout = QVBoxLayout(self._card)
        self._layout.setContentsMargins(10, 10, 10, 10)

        self._button = QPushButton("Look Up")
        self._button.clicked.connect(lambda: self.lookup_requested.emit(self._term))
        self._body = QLabel()
        self._body.setWordWrap(True)
        self._body.setTextFormat(Qt.TextFormat.RichText)
        self._body.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setWidget(self._body)
        self._layout.addWidget(self._button)
        self._layout.addWidget(self._scroll)

        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self.hide)

    # -- modes -------------------------------------------------------------
    def show_chip(self, term: str, pos: QPoint) -> None:
        self._term = term
        self._scroll.hide()
        self._button.show()
        self.setFixedSize(96, 44)
        self._place(pos)
        self._timer.start(self.CHIP_TIMEOUT_MS)

    def show_message(self, html: str) -> None:
        self._timer.stop()
        self._button.hide()
        self._body.setText(html)
        self._scroll.show()
        self.setFixedSize(360, 240)
        self._place(self.pos(), keep=True)

    def show_entries(self, term: str, entries: list[Entry]) -> None:
        self.show_message(render_entries(term, entries))

    def show_loading(self) -> None:
        self.show_message("<i>Looking up…</i>")

    # -- helpers -----------------------------------------------------------
    def contains_global(self, pos: QPoint) -> bool:
        return self.isVisible() and self.frameGeometry().contains(pos)

    def _place(self, pos: QPoint, keep: bool = False) -> None:
        # Chip sits up-left of the cursor so it doesn't cover the app's own menu.
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        area: QRect = screen.availableGeometry()
        x, y = (pos.x(), pos.y()) if keep else (pos.x() - self.width() - 6, pos.y() - self.height() - 6)
        x = max(area.left(), min(x, area.right() - self.width()))
        y = max(area.top(), min(y, area.bottom() - self.height()))
        self.move(x, y)
        self.show()
        self.raise_()


def cursor_pos() -> QPoint:
    return QCursor.pos()
