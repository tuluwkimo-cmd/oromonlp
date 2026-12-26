import json

import pytest

from oromonlp import CharNgramNB, web_api


@pytest.fixture(autouse=True)
def models():
    model = CharNgramNB().fit(["barataan deemee", "the student"], ["om", "en"])
    context = {"mu": 10.0, "margin": 2.0, "markers": {"<s>": 9, "</s>": 9}, "bigrams": {"<s> barnoota": 9}}
    web_api.load_models(json.dumps({"barnoota": 30, "lafa": 9}), json.dumps(model.to_dict()), json.dumps(context))


def test_full_workflow():
    text = "Barnota  lafa bu\u2019aa."
    assert json.loads(web_api.process(text))["text"] == "Barnota lafa bu'aa."
    assert json.loads(web_api.split_text(text))["sentences"] == ["Barnota lafa bu'aa."]
    assert json.loads(web_api.statistics(text, "lafa"))["comparison"]["shared_words"] == 1
    segments = json.loads(web_api.spelling(text))["segments"]
    assert "".join(s["text"] for s in segments) == "Barnota lafa bu'aa."
    assert [s["text"] for s in segments if s.get("status") == "likely_error"] == ["Barnota"]
    assert set(json.loads(web_api.identify("barataan"))) == {"om", "en"}


def test_useful_errors():
    with pytest.raises(ValueError, match="enter some text"):
        web_api.process("   ")
    with pytest.raises(ValueError, match="characters"):
        web_api.split_text("a" * (web_api.MAX_CHARS + 1))


def test_translation_check():
    web_api.load_english(json.dumps(["student"]))
    findings = json.loads(web_api.translation("The student has 2 pens", "barataan student"))["findings"]
    kinds = [f["kind"] for f in findings]
    assert "English words left untranslated" in kinds and "Number missing from the translation" in kinds
