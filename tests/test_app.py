import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint

from win_dictionary.app import App
from win_dictionary.dictionary import Definition, Entry, Meaning


class StubReader:
    def __init__(self, text): self.text = text
    def read(self): return self.text


class StubDict:
    def lookup(self, term): return [Entry(term, None, [Meaning("noun", [Definition("x")])])]


def test_selection_shows_chip_and_lookup_shows_card():
    app = App(StubReader("Ephemeral,"), StubDict())
    app._detect_selection(300, 300)
    app.qt.processEvents()
    assert app.popup.isVisible() and app.popup._term == "ephemeral"
    app._lookup("ephemeral")
    import time
    for _ in range(50):
        app.qt.processEvents(); time.sleep(0.01)
    assert app.popup._scroll.isVisible() and "ephemeral" in app.popup._body.text()


def test_no_selection_shows_nothing():
    app = App(StubReader(None), StubDict())
    app.popup.hide()
    app._detect_selection(10, 10)
    app.qt.processEvents()
    assert not app.popup.isVisible()
