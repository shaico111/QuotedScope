"""The matched-label follow-up: equal training counts and the numbers reported in docs/post_midterm/22_matched_states.md."""
import json

from scripts import matched_states as M


def test_matched_arms_have_the_same_intent_and_state_counts():
    families = json.loads(M.ARCHIVE.read_text(encoding="utf-8"))["families"]
    counts = M.training_counts(families)
    assert len(families) == 92 and counts["S"] == counts["CF"]


def test_reported_gains():
    saved, dev = json.loads(M.ARCHIVE.read_text(encoding="utf-8")), M.read("dev_eval")
    for name, expected in (("matched", (11.7, 8.3, 10.0)), ("original", (8.3, 15.0, 11.7))):
        _, gain, _ = M.compare(saved[name], dev)
        assert tuple(round(100 * float(gain[k].mean()), 1) for k in ("att", "pipeline", "average")) == expected
        assert len(gain["average"]) == 12
