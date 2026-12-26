import pytest

from oromonlp.practice import build_questions, kind_of, word_groups
from oromonlp.translation import check_translation, numbers


def test_word_groups_drop_rare_variants():
    groups = word_groups({"adda": 500, "aadaa": 200, "addda": 41, "nama": 90, "namaa": 3})
    assert groups == {"ada": ["adda", "aadaa"]}


def test_kind():
    assert kind_of(["lafa", "lafaa"]) == "ending"
    assert kind_of(["adda", "aadaa"]) == "inside"


def test_questions_blank_the_word_and_keep_the_source():
    text = "Uummanni kun aadaa bareedaa fi seenaa dheeraa qaba. " * 3 + "Adda aadaa " * 60
    questions = build_questions([{"text": text, "title": "T", "url": "u"}])
    assert len(questions) == 1  # a repeated sentence is asked once
    assert questions[0]["answer"] == "aadaa" and questions[0]["options"] == ["aadaa", "adda"]
    assert questions[0]["before"] + questions[0]["answer"] + questions[0]["after"] == \
        "Uummanni kun aadaa bareedaa fi seenaa dheeraa qaba."


ORO = {"barattoonni", "kitaaba", "bitan", "mana"}
ENG = {"students", "books", "bought", "school"}


def kinds(source, target):
    return [f["kind"] for f in check_translation(source, target, oromo_words=ORO, english_words=ENG)]


def test_clean_translation_has_no_findings():
    assert kinds("The students bought 25 books.", "Barattoonni kitaaba 25 bitan.") == []


def test_problems_are_reported():
    found = kinds("The students bought 1,000 books.", "Barattoonni books 100 bitan bitan bitan.")
    assert found == ["Number missing from the translation", "Number not in the English text",
                     "English words left untranslated", "Repeated wording"]


def test_numbers_ignore_thousands_commas():
    assert numbers("1,000 and 3.5") == numbers("1000 fi 3.5")


def test_empty_input():
    with pytest.raises(ValueError):
        kinds("", "mana")
