from oromonlp.context import BigramModel, ContextChecker, sentence_words
from oromonlp.spelling import LengthChecker

TEXTS = ["Lafa qotan. " * 20, "Uffata laafaa bitan. " * 20]


def checker(margin=1.0):
    counts = {}
    for text in TEXTS:
        for sentence in sentence_words(text):
            for word in sentence[1:-1]:
                counts[word] = counts.get(word, 0) + 1
    return ContextChecker(LengthChecker(counts, max_rare=5, min_count=2, ratio=1), BigramModel.train(TEXTS),
                          margin=margin)


def test_sentence_markers():
    assert sentence_words("Lafa qotan.") == [["<s>", "lafa", "qotan", "</s>"]]


def test_real_word_error_is_found_from_context():
    finding = checker().check("laafaa", "<s>", "qotan")
    assert finding.status == "likely_error" and finding.alternatives[0][0] == "lafa"


def test_fitting_word_is_left_alone():
    assert checker().check("lafa", "<s>", "qotan").status == "both_forms"
    assert checker().check("laafaa", "uffata", "bitan").status == "both_forms"


def test_word_without_a_twin():
    assert checker().check("uffata", "<s>", "laafaa").status == "ok"


def test_check_text_uses_sentence_neighbours():
    text = "Laafaa qotan. Uffata laafaa bitan"
    found = checker().check_text(text)
    assert [text[a:b] for a, b, _ in found] == ["Laafaa", "qotan", "Uffata", "laafaa", "bitan"]
    assert [f.status for _, _, f in found if f.word == "laafaa"] == ["likely_error", "both_forms"]
