from win_dictionary.selection import SelectionReader


class FakePlatform:
    def __init__(self, selected, cls="Notepad", clip="old"):
        self.selected, self.cls, self.clip, self.seq = selected, cls, clip, 0

    def foreground_class(self): return self.cls
    def clipboard_sequence(self): return self.seq
    def get_clipboard(self): return self.clip
    def set_clipboard(self, text): self.clip = text; self.seq += 1

    def send_copy(self):
        if self.selected:
            self.clip = self.selected
            self.seq += 1


def test_reads_selection_and_restores_clipboard():
    p = FakePlatform("ephemeral")
    assert SelectionReader(p, timeout=0.1).read() == "ephemeral"
    assert p.clip == "old"


def test_no_selection_returns_none_and_keeps_clipboard():
    p = FakePlatform(None)
    assert SelectionReader(p, timeout=0.05).read() is None
    assert p.clip == "old"


def test_console_windows_are_skipped():
    p = FakePlatform("x", cls="CASCADIA_HOSTING_WINDOW_CLASS")
    assert SelectionReader(p).read() is None
    assert p.seq == 0
