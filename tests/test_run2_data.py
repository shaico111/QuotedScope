"""The published messages give exactly the published datasets, in the documented sizes."""
from scripts import run2_data as D
from scripts.qs import pipeline as P


def test_published_data_is_complete(tmp_path):
    families = D.read(D.PUBLIC / "families.jsonl")
    P.export(families, tmp_path)
    for name, size in {"train_main": 286, "arm_S": 346, "arm_CF": 346, "dev_tune": 40, "dev_eval": 53}.items():
        made = (tmp_path / f"{name}.jsonl").read_text(encoding="utf-8")
        assert made == (D.PUBLIC / f"{name}.jsonl").read_text(encoding="utf-8")
        assert len(made.splitlines()) == size


def test_only_training_and_development_messages():
    families = D.read(D.PUBLIC / "families.jsonl")
    assert {r["spec"]["pool"] for r in families} == {"train", "dev_tune", "dev_eval"}
    assert all(r["spec"]["spec_id"].startswith(("r2-train", "r2-dev")) for r in families)


def test_fold_messages():
    gold = D.fold_gold(D.read(D.PUBLIC / "families.jsonl"))
    assert [sum(r["role"] == x for r in gold) for x in ("standard", "contrast_a", "contrast_b")] == [104, 182, 182]
