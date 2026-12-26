import pytest

from oromonlp import sentences, tokenize, words


def texts(value, **options):
    return [t.text for t in tokenize(value, **options)]


def test_hudhaa_stays_inside_the_word():
    assert words("Bu'aa har'aa ga'aa dha.") == ["bu'aa", "har'aa", "ga'aa", "dha"]


def test_curly_apostrophe_word_is_unified():
    assert words("bu\u2019aa") == ["bu'aa"]


def test_punctuation_numbers_and_options():
    value = "Barattoonni 25, barsiisaan 1.5!"
    assert texts(value) == ["Barattoonni", "25", ",", "barsiisaan", "1.5", "!"]
    assert texts(value, keep_punctuation=False, keep_numbers=False) == ["Barattoonni", "barsiisaan"]


def test_ordinal_suffix_and_hyphen():
    assert texts("Kutaa 12ffaa") == ["Kutaa", "12ffaa"]
    assert texts("sirna-barnootaa") == ["sirna-barnootaa"]
    assert texts("sirna-barnootaa", split_hyphens=True) == ["sirna", "-", "barnootaa"]


def test_offsets_point_into_the_input():
    value = "Nagaa, addunyaa!"
    assert all(value[t.start:t.end] == t.text for t in tokenize(value))


def test_sentence_boundaries():
    assert sentences("Ani dhufe. Isheen hoo? Gaarii!") == ["Ani dhufe.", "Isheen hoo?", "Gaarii!"]


def test_titles_initialisms_and_decimals_do_not_split():
    value = "Dr. Caalaa bara 2015 A.L.I keessa qabxii 3.5 argate."
    assert sentences(value) == [value]


def test_kkf_splits_only_before_a_capital():
    assert len(sentences("Buna, boqqolloo fi kkf. Kanaaf deemne.")) == 2
    assert len(sentences("Buna fi kkf. oomishu.")) == 1


def test_mixed_language_and_ethiopic_marks():
    assert words("Python jechuun afaan sagantaa dha።") == ["python", "jechuun", "afaan", "sagantaa", "dha"]
    assert len(sentences("ሰላም ነው። Akkam jirta?")) == 2


def test_empty_and_invalid():
    assert tokenize("") == [] and sentences("  \n ") == []
    with pytest.raises(TypeError):
        tokenize(None)
