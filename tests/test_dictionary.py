import httpx
import pytest
import respx

from win_dictionary.dictionary import (
    API_URL,
    Dictionary,
    NetworkError,
    NotFound,
    clean_selection,
)

SAMPLE = [
    {
        "word": "hello",
        "phonetic": "/həˈləʊ/",
        "meanings": [
            {
                "partOfSpeech": "noun",
                "definitions": [{"definition": "A greeting.", "example": "Hello!"}],
                "synonyms": ["hi"],
            }
        ],
    }
]


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("  Hello,\n", "hello"),
        ("“ephemeral”", "ephemeral"),
        ("ice cream", "ice cream"),
        ("", None),
        ("12345", None),
        ("this is far too many words", None),
        ("x" * 100, None),
    ],
)
def test_clean_selection(raw, expected):
    assert clean_selection(raw) == expected


@respx.mock
def test_lookup_parses_and_caches():
    route = respx.get(API_URL + "hello").mock(return_value=httpx.Response(200, json=SAMPLE))
    d = Dictionary()
    entries = d.lookup("hello")
    assert entries[0].phonetic == "/həˈləʊ/"
    assert entries[0].meanings[0].definitions[0].example == "Hello!"
    d.lookup("hello")
    assert route.call_count == 1


@respx.mock
def test_lookup_not_found():
    respx.get(API_URL + "zzzq").mock(return_value=httpx.Response(404, json={}))
    with pytest.raises(NotFound):
        Dictionary().lookup("zzzq")


@respx.mock
def test_lookup_network_error():
    respx.get(API_URL + "hello").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(NetworkError):
        Dictionary().lookup("hello")


@respx.mock
def test_multiword_term_is_url_encoded():
    respx.get(API_URL + "ice%20cream").mock(return_value=httpx.Response(200, json=SAMPLE))
    assert Dictionary().lookup("ice cream")
