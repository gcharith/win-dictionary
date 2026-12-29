"""Dictionary lookups backed by the free dictionaryapi.dev service."""

from __future__ import annotations

import re
from urllib.parse import quote
from dataclasses import dataclass, field

import httpx

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/"
MAX_WORDS = 3  # selections longer than this are not treated as lookups


class DictionaryError(Exception):
    """Base class for lookup failures shown to the user."""


class NotFound(DictionaryError):
    pass


class NetworkError(DictionaryError):
    pass


@dataclass(frozen=True)
class Definition:
    text: str
    example: str | None = None


@dataclass(frozen=True)
class Meaning:
    part_of_speech: str
    definitions: list[Definition] = field(default_factory=list)
    synonyms: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Entry:
    word: str
    phonetic: str | None
    meanings: list[Meaning]


def clean_selection(raw: str) -> str | None:
    """Normalize selected text into a lookup term, or None if unsuitable."""
    text = " ".join(raw.split()).strip(" \t\"'“”‘’.,;:!?()[]{}<>")
    if not text or len(text) > 60:
        return None
    if len(text.split()) > MAX_WORDS:
        return None
    if not re.search(r"[^\W\d_]", text):  # needs at least one letter
        return None
    return text.lower()


def parse_entries(payload: list[dict]) -> list[Entry]:
    entries = []
    for item in payload:
        phonetic = item.get("phonetic") or next(
            (p["text"] for p in item.get("phonetics", []) if p.get("text")), None
        )
        meanings = [
            Meaning(
                part_of_speech=m.get("partOfSpeech", ""),
                definitions=[
                    Definition(d["definition"], d.get("example"))
                    for d in m.get("definitions", [])
                    if d.get("definition")
                ],
                synonyms=m.get("synonyms", [])[:6],
            )
            for m in item.get("meanings", [])
        ]
        entries.append(Entry(item.get("word", ""), phonetic, meanings))
    return entries


class Dictionary:
    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(timeout=5.0)
        self._cache: dict[str, list[Entry]] = {}

    def lookup(self, term: str) -> list[Entry]:
        if term in self._cache:
            return self._cache[term]
        try:
            resp = self._client.get(API_URL + quote(term))
        except httpx.HTTPError as exc:
            raise NetworkError("Couldn't reach the dictionary service.") from exc
        if resp.status_code == 404:
            raise NotFound(f"No definition found for “{term}”.")
        if resp.status_code != 200:
            raise NetworkError(f"Dictionary service error ({resp.status_code}).")
        entries = parse_entries(resp.json())
        self._cache[term] = entries
        return entries
