"""The published test files are the locked ones and give the published results."""
from scripts import run2_test as T


def test_published_test_gives_the_published_results():
    gold, predictions = T.load()
    assert [len(gold[k]) for k in ("standard", "pairs", "human")] == [101, 94, 24]
    result, saved = T.score(gold, predictions), T.read(T.RESULTS / "test_results.json")
    assert not [d for k in result for d in T.differences(result[k], saved[k], k)]


def test_a_changed_number_is_found():
    assert T.differences({"a": [0.12341, None]}, {"a": [0.1234, None]}) == []
    assert T.differences({"a": [0.1244]}, {"a": [0.1234]}) == ["/a/0: 0.1244 instead of 0.1234"]
