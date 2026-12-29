# win-dictionary

A "Look Up" for Windows, like the one on macOS. Select a word in almost any app,
right-click, and a small **Look Up** button appears next to the cursor. Click it
for the definition, phonetics, examples and synonyms.

## How it works

Windows apps each own their right-click menu, so a third-party tool can't add an
entry to all of them. Instead, a tray app watches for right-clicks. On each one
it briefly copies the selection (Ctrl+C), restores your clipboard text, and, if
the selection looks like a word or short phrase, shows the chip beside the app's
own menu. Definitions come from [dictionaryapi.dev](https://dictionaryapi.dev)
(English, no API key, needs internet).

## Run (Windows)

```
uv sync
uv run win-dictionary
```

A tray icon appears; use it to pause or quit.

## Known limitations

- Terminal/console windows are skipped (Ctrl+C there would interrupt processes).
- Only text on the clipboard is restored; images or files copied just before a
  lookup are replaced by the lookup's copy and then cleared back to the old text.
- Apps running as administrator ignore input from a non-elevated process.
- English only; selections over 3 words are ignored.

## Development

```
uv run pytest
```

Logic and UI are tested headlessly (Qt offscreen); the Windows-specific hooks
in `selection.py` and `app.py` need manual testing on Windows.
