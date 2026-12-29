import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from win_dictionary.dictionary import Definition, Entry, Meaning
from win_dictionary.popup import Popup, render_entries

ENTRY = Entry("hi", "/haɪ/", [Meaning("noun", [Definition("A <greeting>.", "Hi!")], ["hello"])])


def test_render_escapes_html_and_includes_parts():
    html = render_entries("hi", [ENTRY])
    assert "&lt;greeting&gt;" in html and "/haɪ/" in html and "hello" in html


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_chip_then_card(app):
    p = Popup()
    got = []
    p.lookup_requested.connect(got.append)
    p.show_chip("hi", QPoint(500, 500))
    assert p.isVisible() and p._button.isVisible()
    p._button.click()
    assert got == ["hi"]
    p.show_entries("hi", [ENTRY])
    assert not p._button.isVisible() and p._scroll.isVisible()
