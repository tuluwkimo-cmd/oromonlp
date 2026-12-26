import unicodedata

import pytest

from oromonlp import find_issues, normalize


def test_nfc_composition():
    decomposed = unicodedata.normalize("NFD", "café")
    result = normalize(decomposed)
    assert result.text == "café" and "N1" in result.changes


@pytest.mark.parametrize("mark", ["\u2019", "\u2018", "\u02bc", "`", "\u00b4"])
def test_apostrophe_variants_become_hudhaa(mark):
    result = normalize(f"bu{mark}aa")
    assert result.text == "bu'aa" and result.changes == {"N4": 1}


def test_quotation_marks_are_not_turned_into_hudhaa():
    assert normalize("\u2018nagaa\u2019 jedhe").text == "\u2018nagaa\u2019 jedhe"


def test_hudhaa_and_punctuation_are_preserved():
    text = "Har'a, bu'aa gaarii arganne! Re'ee 2.5 bitte?"
    assert normalize(text).text == text


def test_whitespace_and_invisible_characters():
    assert normalize("  Ani\u200b   barataa\t dha.  \r\n\r\n\r\nGalatoomi. ").text == \
        "Ani barataa dha.\n\nGalatoomi."


def test_html_removed_but_comparison_signs_kept():
    assert normalize("<b>Nagaa</b> 3 < 4").text == "Nagaa 3 < 4"


def test_empty_input():
    assert normalize("").text == "" and normalize("").changes == {}
    assert find_issues("") == []


@pytest.mark.parametrize("bad", [None, 5, b"nagaa"])
def test_invalid_input(bad):
    with pytest.raises(TypeError):
        normalize(bad)


def test_malformed_text_is_reported_not_changed():
    kinds = {i.kind for i in find_issues("baaay'ee barumsaA Ã© Jaarraa III")}
    assert kinds == {"same letter three or more times", "capital letter inside a word", "broken encoding"}
