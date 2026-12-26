import pytest

from oromonlp import CharNgramNB
from oromonlp.evaluation import classification_report

TEXTS = ["barataan mana barumsaa deeme fi barsiisaan dhufe", "the student went to school and the teacher came"]


def test_identifies_and_round_trips():
    model = CharNgramNB().fit(TEXTS, ["om", "en"])
    copy = CharNgramNB.from_dict(model.to_dict())
    assert model.predict("barsiisaan deeme") == copy.predict("barsiisaan deeme") == "om"
    assert model.predict("the school") == "en"
    assert model.predict("123 !!") == "unknown"


def test_fit_rejects_bad_input():
    with pytest.raises(ValueError):
        CharNgramNB().fit([], [])


def test_report_values():
    report = classification_report(["a", "a", "b", "b"], ["a", "b", "b", "b"])
    assert report["accuracy"] == 0.75
    assert report["confusion_matrix"] == [[1, 1], [0, 2]]
    assert round(report["macro_f1"], 4) == 0.7333


def test_report_three_classes():
    report = classification_report(list("aabbcc"), list("abbbca"))
    assert report["per_class"]["b"] == {"precision": 2 / 3, "recall": 1.0, "f1": 0.8, "support": 2}
    assert report["macro_f1"] == pytest.approx((0.5 + 0.8 + 2 / 3) / 3)


def test_report_rejects_length_mismatch():
    with pytest.raises(ValueError):
        classification_report(["a"], [])
