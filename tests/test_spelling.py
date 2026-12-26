from oromonlp import LengthChecker, skeleton

COUNTS = {"lafa": 40, "laafaa": 12, "barnoota": 30, "barnota": 1}


def test_skeleton():
    assert skeleton("Laafaa") == skeleton("lafa") == "lafa"


def test_rare_form_is_flagged_with_suggestion():
    finding = LengthChecker(COUNTS).check("barnota")
    assert finding.status == "likely_error" and finding.alternatives[0] == ("barnoota", 30)


def test_two_real_words_are_not_called_errors():
    assert LengthChecker(COUNTS).check("laafaa").status == "both_forms"


def test_unknown_and_ok():
    checker = LengthChecker(COUNTS)
    assert checker.check("xyz").status == "unknown"
    assert checker.check("xyz").alternatives == []


def test_check_text_offsets():
    text = "Barnota lafa"
    found = LengthChecker(COUNTS).check_text(text)
    assert [text[a:b] for a, b, _ in found] == ["Barnota", "lafa"]
