from oromonlp import analyze, compare


def test_counts():
    stats = analyze("Buna dhugi. Buna gaarii dha.")
    assert (stats["words"], stats["unique_words"], stats["sentences"]) == (5, 4, 2)
    assert stats["average_sentence_length"] == 2.5
    assert stats["top_words"][0] == ("buna", 2)
    assert stats["words_used_once"] == 3


def test_stopwords_only_affect_the_ranking():
    stats = analyze("buna fi aannan fi", remove_stopwords=True)
    assert "fi" not in dict(stats["top_words"]) and stats["words"] == 4


def test_empty():
    stats = analyze("")
    assert stats["words"] == 0 and stats["average_sentence_length"] == 0.0


def test_compare():
    result = compare("buna gaarii", "aannan gaarii")
    assert result["shared_words"] == 1 and result["jaccard_similarity"] == 0.333
    assert result["more_in_first"] == ["buna"] and result["more_in_second"] == ["aannan"]
