"""Regression and negative tests for the stored blind comparison."""

import unittest
from copy import deepcopy
from . import compare


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = compare.run()
        cls.reader = compare.read_jsonl(compare.HERE / "reader.jsonl")
        cls.plan = compare.read_jsonl(compare.HERE / "author_v3.jsonl")

    def test_observed_groups(self):
        fixed = [r for r in self.rows if not r["open_key"]]
        held = [r for r in fixed if r["withheld"]]
        self.assertEqual((len(fixed), len(held)), (50, 13))
        self.assertEqual(sum(r["including_other"] for r in fixed), 50)
        self.assertEqual(sum(r["neighbour_match"] for r in self.rows), 58)
        self.assertEqual(sum(r["including_other"] for r in self.rows if r["open_key"]), 8)
        self.assertEqual([r["record_id"][-2:] for r in self.rows if r["reader"]["uncertain"]],
                         ["08", "20", "51", "58"])
        self.assertEqual(sum(r["reader"]["naturalness"] == "ok" for r in self.rows), 58)
        self.assertEqual(sum(len(r["intents"]) for r in self.reader), 114)
        self.assertEqual(sum(r["other_count"] for r in self.rows), 11)
        self.assertEqual(sum(len(i["evidence"]) for r in self.reader for i in r["intents"]), 180)

    def test_pair_and_phone_diagnostics(self):
        same = []
        lookup = {r["record_id"][-2:]: r for r in self.rows}
        for n in range(1, 13):
            a, b = [r for r in self.rows if r["pair"] == n and r["role"] == "member"]
            if a["labels"] == b["labels"]:
                same.append(n)
        self.assertEqual(same, [5])
        for left, right in (("46", "55"), ("28", "37"), ("06", "42"), ("20", "51")):
            for field in ("labels", "other_count"):
                self.assertEqual(lookup[left][field], lookup[right][field])
        self.assertIn("DEFERRED", lookup["58"]["reader"]["note"])
        self.assertFalse(any(k["labels"].get("request_refund") == "DEFERRED" for k in lookup["58"]["options"]))

    def test_join_by_id_and_reject_duplicates(self):
        self.assertEqual(list(compare.compare(self.plan, self.reader[::-1])), self.rows)
        with self.assertRaises(ValueError):
            list(compare.compare(self.plan, self.reader[:-1] + self.reader[:1]))

    def test_invalid_evidence_or_state(self):
        for field, value in (("evidence", ["fabricated words"]), ("state", "INVALID")):
            wrong = deepcopy(self.reader)
            wrong[0]["intents"][0][field] = value
            with self.assertRaises(ValueError):
                list(compare.compare(self.plan, wrong))

    def test_other_and_neighbour_are_separate(self):
        wrong = deepcopy(self.reader)
        row = next(r for r in wrong if r["record_id"] == "contrast-16")
        row["intents"] = [i for i in row["intents"] if i["label"] != "other"]
        result = next(r for r in compare.compare(self.plan, wrong) if r["record_id"] == "contrast-16")
        self.assertTrue(result["in_scope_match"])
        self.assertFalse(result["including_other"])
        row["intents"][0]["state"] = "DEFERRED"
        result = next(r for r in compare.compare(self.plan, wrong) if r["record_id"] == "contrast-16")
        self.assertTrue(result["target_match"])
        self.assertFalse(result["neighbour_match"])
