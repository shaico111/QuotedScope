"""QuotedScope task 2 — source partitioning and leakage audit.

Plan reference: MIDTERM_PLAN.md §3.1 (pools), §3.3 (duplicate scope), §6 task 2.

What it does
1. Downloads BANKING77 (PolyAI/banking77) at a pinned Hugging Face revision.
2. Runs data-quality checks (empty / malformed text, label range, length statistics).
3. Finds exact duplicates (normalized text) and near duplicates (character 5-gram
   Jaccard >= 0.8) within and across the official train and test splits.
4. Splits the official train split 90/10 (stratified by label, seed 13) into
   train / dev, then dev 50/50 into dev_tune / dev_eval. Duplicate clusters are
   assigned as a unit, so no exact or near duplicate crosses train/dev/dev halves.
5. Keeps the official test split unchanged (it is also the clean single-intent test)
   and assigns test utterances to generation families (standard, contrast,
   human-written, reserve), again keeping duplicate clusters together.
6. Marks sources that must not seed generation (cross-pool near duplicates,
   repeated copies, label conflicts) and writes manifests + a report.

Outputs (all deterministic for a given revision and seed)
  data/manifests/sources.csv             one row per BANKING77 utterance (no text)
  data/manifests/overlap_report.csv      every exact / near-duplicate pair
  data/manifests/label_distribution.csv  label x pool counts
  data/manifests/manifest_meta.json      revision, file hashes, settings, counts
  data/manifests/partition_report.md     human-readable report

Run:  .venv/Scripts/python scripts/task2_partition.py
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import CountVectorizer

# ---------------------------------------------------------------- settings
REPO_ID = "PolyAI/banking77"
REVISION = "1846984189f2bc0ac51c6fc3a600fa9e1714e0c6"  # HF commit, checked 2026-12-05
SEED = 13
DEV_SHARE = 0.10          # of the official train split
TUNE_SHARE = 0.50         # of dev
NEAR_DUP_THRESHOLD = 0.80 # char 5-gram Jaccard (plan §3.3)
NGRAM = 5
# Test-source families. Capacities cover the stretch sizes of plan §3.1
# (≈1,050 sources for 600 standard messages, ≈390 for 200 contrast pairs, ≈70 human-written).
TEST_FAMILY_SHARES = {"standard": 0.45, "contrast": 0.25, "human": 0.10, "reserve": 0.20}

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MAN = ROOT / "data" / "manifests"
REP = ROOT / "data" / "manifests"


# ---------------------------------------------------------------- helpers
def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize(t: str) -> str:
    t = unicodedata.normalize("NFKC", t).lower()
    return re.sub(r"\s+", " ", t).strip()


def label_names(readme: Path) -> list[str]:
    """Parse the ClassLabel names from the dataset card's YAML header."""
    text = readme.read_text(encoding="utf-8")
    pairs = re.findall(r"^\s+'(\d+)': (\S+)\s*$", text, flags=re.M)
    names = {int(i): n for i, n in pairs}
    assert sorted(names) == list(range(77)), "could not parse 77 label names"
    return [names[i] for i in range(77)]


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def near_duplicate_pairs(texts: list[str], threshold: float) -> pd.DataFrame:
    """All pairs (i < j) with character 5-gram Jaccard >= threshold.

    Texts shorter than 5 characters have no 5-grams; they are matched by exact
    normalized text only (handled by the exact-duplicate pass)."""
    vec = CountVectorizer(analyzer="char", ngram_range=(NGRAM, NGRAM), binary=True, lowercase=False)
    X = vec.fit_transform(texts).astype(np.int32).tocsr()
    sizes = np.asarray(X.sum(axis=1)).ravel()
    XT = X.T.tocsc()
    rows, cols, vals = [], [], []
    step = 1000
    for start in range(0, X.shape[0], step):
        block = (X[start:start + step] @ XT).toarray()  # intersections
        a = sizes[start:start + step][:, None]
        union = a + sizes[None, :] - block
        with np.errstate(divide="ignore", invalid="ignore"):
            jac = np.where(union > 0, block / union, 0.0)
        ii, jj = np.nonzero(jac >= threshold)
        gi = ii + start
        keep = jj > gi
        rows.append(gi[keep]); cols.append(jj[keep]); vals.append(jac[ii[keep], jj[keep]])
    return pd.DataFrame({"i": np.concatenate(rows), "j": np.concatenate(cols),
                         "jaccard": np.round(np.concatenate(vals), 4)})


def stratified_group_assign(df: pd.DataFrame, shares: dict[str, float], rng: np.random.Generator) -> pd.Series:
    """Assign whole clusters to buckets so that, per label, bucket sizes follow `shares`.

    df needs columns: cluster, label_id. A cluster's label is its majority label.
    Clusters are shuffled per label and filled greedily (largest remaining deficit first)."""
    clusters = (df.groupby("cluster")
                  .agg(size=("label_id", "size"),
                       label=("label_id", lambda s: s.value_counts().index[0]))
                  .reset_index())
    out = {}
    names = list(shares)
    for lab, grp in clusters.groupby("label", sort=True):
        grp = grp.sample(frac=1.0, random_state=int(rng.integers(0, 2**31 - 1)))
        total = grp["size"].sum()
        target = {b: shares[b] * total for b in names}
        filled = {b: 0 for b in names}
        for _, row in grp.iterrows():
            b = max(names, key=lambda k: (target[k] - filled[k], -names.index(k)))
            out[row["cluster"]] = b
            filled[b] += row["size"]
    return df["cluster"].map(out)


# ---------------------------------------------------------------- main
def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True); MAN.mkdir(parents=True, exist_ok=True); REP.mkdir(exist_ok=True)
    files = {}
    for split in ("train", "test"):
        p = hf_hub_download(REPO_ID, f"data/{split}-00000-of-00001.parquet", repo_type="dataset",
                            revision=REVISION, local_dir=RAW)
        files[split] = Path(p)
    readme = Path(hf_hub_download(REPO_ID, "README.md", repo_type="dataset", revision=REVISION, local_dir=RAW))
    names = label_names(readme)

    frames = []
    for split, p in files.items():
        d = pd.read_parquet(p)
        d = d.rename(columns={"label": "label_id"})
        d["official_split"] = split
        d["official_index"] = np.arange(len(d))
        d["source_id"] = [f"{'tr' if split == 'train' else 'te'}-{i:05d}" for i in range(len(d))]
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df["label"] = df["label_id"].map(lambda i: names[i])

    # ---- data-quality checks
    quality = {
        "rows": int(len(df)),
        "null_text": int(df["text"].isna().sum()),
        "empty_or_whitespace": int(df["text"].fillna("").str.strip().eq("").sum()),
        "control_characters": int(df["text"].fillna("").str.contains(r"[\x00-\x08\x0b\x0c\x0e-\x1f]").sum()),
        "non_ascii": int(df["text"].fillna("").map(lambda t: any(ord(c) > 127 for c in t)).sum()),
        "label_out_of_range": int((~df["label_id"].between(0, 76)).sum()),
        "missing_label": int(df["label_id"].isna().sum()),
    }
    df["norm"] = df["text"].fillna("").map(normalize)
    df["n_chars"] = df["text"].str.len()
    df["n_words"] = df["text"].str.split().map(len)
    df["shorter_than_ngram"] = df["norm"].str.len() < NGRAM

    # ---- exact duplicates (normalized)
    exact_key = df.groupby("norm").ngroup()
    df["exact_group"] = exact_key
    eg_sizes = df["exact_group"].map(df["exact_group"].value_counts())
    exact_pairs = []
    for _, g in df[eg_sizes > 1].groupby("exact_group"):
        idx = g.index.tolist()
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                exact_pairs.append((idx[a], idx[b], 1.0))
    exact_df = pd.DataFrame(exact_pairs, columns=["i", "j", "jaccard"])
    exact_df["type"] = "exact"

    # ---- near duplicates
    near_df = near_duplicate_pairs(df["norm"].tolist(), NEAR_DUP_THRESHOLD)
    near_df = near_df.merge(exact_df[["i", "j"]], on=["i", "j"], how="left", indicator=True)
    near_df = near_df[near_df["_merge"] == "left_only"].drop(columns="_merge")
    near_df["type"] = "near"
    pairs = pd.concat([exact_df, near_df], ignore_index=True)

    # ---- duplicate clusters (connected components over exact + near pairs)
    n = len(df)
    g = coo_matrix((np.ones(len(pairs)), (pairs["i"], pairs["j"])), shape=(n, n))
    _, comp = connected_components(g, directed=False)
    df["cluster"] = comp

    # label conflicts: an exact-duplicate group whose members carry different labels
    conflict_groups = df.groupby("exact_group")["label_id"].nunique()
    df["label_conflict"] = df["exact_group"].map(conflict_groups) > 1

    # ---- split official train into train / dev / (dev_tune, dev_eval)
    rng = np.random.default_rng(SEED)
    tr = df[df["official_split"] == "train"].copy()
    tr["pool"] = stratified_group_assign(tr, {"train": 1 - DEV_SHARE, "dev": DEV_SHARE}, rng)
    dev = tr[tr["pool"] == "dev"].copy()
    dev["pool"] = stratified_group_assign(dev, {"dev_tune": TUNE_SHARE, "dev_eval": 1 - TUNE_SHARE}, rng)
    tr.loc[dev.index, "pool"] = dev["pool"]
    df.loc[tr.index, "pool"] = tr["pool"]
    df.loc[df["official_split"] == "test", "pool"] = "test"

    # ---- cross-pool overlap
    pool = df["pool"].to_numpy()
    pairs["pool_i"] = pool[pairs["i"]]; pairs["pool_j"] = pool[pairs["j"]]
    pairs["cross_pool"] = pairs["pool_i"] != pairs["pool_j"]
    pairs["same_label"] = df["label_id"].to_numpy()[pairs["i"]] == df["label_id"].to_numpy()[pairs["j"]]
    train_dev_cross = pairs[pairs["cross_pool"] & pairs["pool_i"].ne("test") & pairs["pool_j"].ne("test")]
    assert train_dev_cross.empty, "duplicate cluster crosses train/dev pools — cluster assignment failed"

    # test utterances with an exact/near duplicate in train or dev
    test_mask = df["pool"].eq("test").to_numpy()
    touches = set()
    for i, j in zip(pairs["i"], pairs["j"]):
        if test_mask[i] != test_mask[j]:
            touches.add(i if test_mask[i] else j)
    df["test_overlaps_trainpool"] = df.index.isin(sorted(touches))

    # ---- generation eligibility
    reasons = pd.Series("", index=df.index)
    reasons[df["label_conflict"]] = "label_conflict"
    # near-identical utterances with different labels: the label is contestable -> do not seed generation
    disagree = set(pairs.loc[~pairs["same_label"], "i"]) | set(pairs.loc[~pairs["same_label"], "j"])
    reasons[df.index.isin(sorted(disagree)) & reasons.eq("")] = "near_dup_label_disagreement"
    first_in_group = ~df.duplicated(subset=["pool", "exact_group"], keep="first")
    reasons[(~first_in_group) & reasons.eq("")] = "repeated_copy_in_pool"
    reasons[df["test_overlaps_trainpool"] & reasons.eq("")] = "test_near_dup_of_train_or_dev"
    reasons[df["text"].fillna("").str.strip().eq("") & reasons.eq("")] = "empty_text"
    df["generation_eligible"] = reasons.eq("")
    df["exclusion_reason"] = reasons

    # ---- test families (eligible test sources only; clusters kept together)
    te = df[df["pool"].eq("test") & df["generation_eligible"]].copy()
    te["test_family"] = stratified_group_assign(te, TEST_FAMILY_SHARES, rng)
    df["test_family"] = ""
    df.loc[te.index, "test_family"] = te["test_family"]

    # ---- outputs
    cols = ["source_id", "official_split", "official_index", "label_id", "label", "pool", "test_family",
            "generation_eligible", "exclusion_reason", "n_words", "n_chars", "cluster", "label_conflict"]
    sources = df[cols].sort_values(["official_split", "official_index"])
    sources.to_csv(MAN / "sources.csv", index=False, lineterminator="\n")

    sid = df["source_id"].to_numpy()
    overlap = pd.DataFrame({
        "source_a": sid[pairs["i"]], "source_b": sid[pairs["j"]], "type": pairs["type"],
        "jaccard": pairs["jaccard"], "pool_a": pairs["pool_i"], "pool_b": pairs["pool_j"],
        "cross_pool": pairs["cross_pool"], "same_label": pairs["same_label"]})
    overlap = overlap.sort_values(["type", "source_a", "source_b"])
    overlap.to_csv(MAN / "overlap_report.csv", index=False, lineterminator="\n")

    dist = pd.crosstab(df["label"], df["pool"]).reindex(columns=["train", "dev_tune", "dev_eval", "test"])
    fam = pd.crosstab(df.loc[te.index, "label"], df.loc[te.index, "test_family"])
    dist = dist.join(fam.add_prefix("test_family_"), how="left").fillna(0).astype(int)
    dist.to_csv(MAN / "label_distribution.csv", lineterminator="\n")

    counts = {
        "pools": df["pool"].value_counts().reindex(["train", "dev_tune", "dev_eval", "test"]).astype(int).to_dict(),
        "test_families": te["test_family"].value_counts().reindex(list(TEST_FAMILY_SHARES)).astype(int).to_dict(),
        "generation_eligible_by_pool": df[df["generation_eligible"]]["pool"].value_counts()
            .reindex(["train", "dev_tune", "dev_eval", "test"]).astype(int).to_dict(),
        "exclusions": df["exclusion_reason"].replace("", "eligible").value_counts().to_dict(),
        "exact_duplicate_pairs": int((pairs["type"] == "exact").sum()),
        "near_duplicate_pairs": int((pairs["type"] == "near").sum()),
        "cross_pool_pairs": pairs[pairs["cross_pool"]].groupby(["pool_i", "pool_j", "type"]).size()
            .rename("n").reset_index().to_dict("records"),
        "pairs_with_different_labels": int((~pairs["same_label"]).sum()),
        "label_conflict_utterances": int(df["label_conflict"].sum()),
        "shorter_than_5_chars": int(df["shorter_than_ngram"].sum()),
        "labels_per_pool_min_max": {p: [int(dist[p].min()), int(dist[p].max())] for p in ["train", "dev_tune", "dev_eval", "test"]},
        "labels_missing_per_pool": {p: int((dist[p] == 0).sum()) for p in ["train", "dev_tune", "dev_eval", "test"]},
    }
    meta = {
        "dataset": REPO_ID, "revision": REVISION,
        "file_sha256": {k: sha256_file(v) for k, v in files.items()},
        "seed": SEED, "dev_share": DEV_SHARE, "tune_share": TUNE_SHARE,
        "near_dup": {"method": f"char {NGRAM}-gram Jaccard on NFKC-lowercased, whitespace-collapsed text",
                     "threshold": NEAR_DUP_THRESHOLD},
        "test_family_shares": TEST_FAMILY_SHARES,
        "quality": quality, "counts": counts,
        "length_words": {p: {"mean": round(float(g.mean()), 2), "median": float(g.median()),
                             "p95": round(float(g.quantile(0.95)), 1), "max": int(g.max())}
                         for p, g in df.groupby("pool")["n_words"]},
        "manifest_sha256": {f: sha256_file(MAN / f) for f in ["sources.csv", "overlap_report.csv", "label_distribution.csv"]},
        "script": "scripts/task2_partition.py", "git_commit_at_run": git_commit(),
        "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (MAN / "manifest_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # examples for the report (short, public BANKING77 text)
    ex_conf = df[df["label_conflict"]].sort_values(["exact_group", "official_split"]).groupby("exact_group").head(2).head(6)
    near_cross = pairs[(pairs["type"] == "near") & pairs["cross_pool"]].head(4)
    diff_label = pairs[~pairs["same_label"]]
    write_report(meta, df, dist, ex_conf, near_cross, diff_label)
    print(json.dumps(counts, indent=2))


def write_report(meta, df, dist, ex_conf, near_cross, diff_label) -> None:
    c, q = meta["counts"], meta["quality"]
    L = []
    L.append("# Task 2 — Source Partitioning and Leakage Audit\n")
    L.append(f"Generated by `{meta['script']}` on {meta['run_utc']} (UTC). Do not edit by hand; re-run the script.\n")
    L.append("## Inputs\n")
    L.append(f"- Dataset `{meta['dataset']}`, revision `{meta['revision']}`")
    L.append(f"- Parquet SHA-256: train `{meta['file_sha256']['train'][:16]}…`, test `{meta['file_sha256']['test'][:16]}…`")
    L.append(f"- Seed {meta['seed']}; dev = {meta['dev_share']:.0%} of official train; dev split {meta['tune_share']:.0%} / {1-meta['tune_share']:.0%} into dev_tune / dev_eval")
    L.append(f"- Near duplicates: {meta['near_dup']['method']}, threshold {meta['near_dup']['threshold']}\n")
    L.append("## Data quality\n")
    L.append("| Check | Count |\n| --- | --- |")
    for k, v in q.items():
        L.append(f"| {k.replace('_', ' ')} | {v} |")
    L.append(f"| texts shorter than 5 characters (exact-match only) | {c['shorter_than_5_chars']} |\n")
    L.append("## Pools\n")
    L.append("| Pool | Utterances | Generation-eligible | Labels present | Min / max per label | Words: mean / median / p95 / max |\n| --- | --- | --- | --- | --- | --- |")
    for p in ["train", "dev_tune", "dev_eval", "test"]:
        lw = meta["length_words"][p]
        mn, mx = c["labels_per_pool_min_max"][p]
        L.append(f"| {p} | {c['pools'][p]} | {c['generation_eligible_by_pool'][p]} | {77 - c['labels_missing_per_pool'][p]}/77 | {mn} / {mx} | {lw['mean']} / {lw['median']} / {lw['p95']} / {lw['max']} |")
    L.append("\nThe official test split is unchanged (3,080 utterances) and remains the clean single-intent test for Model A.\n")
    L.append("## Test-source families (generation-eligible test utterances only)\n")
    L.append("| Family | Sources | Use (plan §3.1) |\n| --- | --- | --- |")
    use = {"standard": "generated standard test messages; probe originals come from these messages",
           "contrast": "generated contrast pairs (both versions share the pair's sources)",
           "human": "human-written test messages",
           "reserve": "unused; replacements and contingencies"}
    for f, nf in c["test_families"].items():
        L.append(f"| {f} | {nf} | {use[f]} |")
    L.append("\nCapacity check against the stretch sizes: ≈1,050 sources for 600 standard messages, ≈390 for 200 contrast pairs, ≈70 for 40 human-written messages.\n")
    L.append("## Duplicates and leakage\n")
    L.append(f"- Exact-duplicate pairs (normalized text): **{c['exact_duplicate_pairs']}**")
    L.append(f"- Near-duplicate pairs (Jaccard ≥ {meta['near_dup']['threshold']}, excluding exact): **{c['near_duplicate_pairs']}**")
    L.append(f"- Pairs whose two utterances carry different labels: **{c['pairs_with_different_labels']}**; utterances in exact-duplicate groups with conflicting labels: **{c['label_conflict_utterances']}**")
    L.append("- Duplicate clusters were assigned to one pool as a unit, so **no exact or near duplicate crosses train / dev_tune / dev_eval** (asserted by the script).\n")
    L.append("Cross-pool pairs (all involve the official test split, which cannot be moved):\n")
    L.append("| Pool A | Pool B | Type | Pairs |\n| --- | --- | --- | --- |")
    for r in c["cross_pool_pairs"]:
        L.append(f"| {r['pool_i']} | {r['pool_j']} | {r['type']} | {r['n']} |")
    if not c["cross_pool_pairs"]:
        L.append("| — | — | — | 0 |")
    L.append("\n## Generation-source exclusions\n")
    L.append("| Status | Utterances |\n| --- | --- |")
    for k, v in sorted(c["exclusions"].items(), key=lambda kv: -kv[1]):
        L.append(f"| {k} | {v} |")
    L.append("\n- `test_near_dup_of_train_or_dev`: test utterances with an exact or near duplicate in train/dev are kept in the clean test but never seed generated test records.")
    L.append("- `repeated_copy_in_pool`: only the first copy of an exact duplicate seeds generation.")
    L.append("- `label_conflict`: identical text with different labels (possible label noise) never seeds generation.")
    L.append("- `near_dup_label_disagreement`: near-identical utterances carrying different labels (see the table below); the label is contestable, so neither copy seeds generation. Official labels and the clean test are not changed.\n")
    if len(ex_conf):
        L.append("### Example label conflicts\n")
        L.append("| Source | Pool | Label | Text |\n| --- | --- | --- | --- |")
        for _, r in ex_conf.iterrows():
            L.append(f"| {r['source_id']} | {r['pool']} | `{r['label']}` | {r['text'].replace('|', '/')} |")
        L.append("")
    if len(near_cross):
        L.append("### Example cross-pool near duplicates\n")
        L.append("| A | B | Jaccard | Text A | Text B |\n| --- | --- | --- | --- | --- |")
        for _, r in near_cross.iterrows():
            a, b = df.loc[r["i"]], df.loc[r["j"]]
            L.append(f"| {a['source_id']} ({a['pool']}) | {b['source_id']} ({b['pool']}) | {r['jaccard']} | {a['text'].replace('|', '/')} | {b['text'].replace('|', '/')} |")
        L.append("")
    if len(diff_label):
        L.append("### Near-identical utterances with different labels (possible label noise)\n")
        L.append("Kept in their pools with their official labels; listed for the annotation guide and the label-noise analysis in task 8b.\n")
        L.append("| A | B | Jaccard | Label A | Label B | Text A | Text B |\n| --- | --- | --- | --- | --- | --- | --- |")
        for _, r in diff_label.iterrows():
            a, b = df.loc[r["i"]], df.loc[r["j"]]
            L.append(f"| {a['source_id']} ({a['pool']}) | {b['source_id']} ({b['pool']}) | {r['jaccard']} | `{a['label']}` | `{b['label']}` | {a['text'].replace('|', '/')} | {b['text'].replace('|', '/')} |")
        L.append("")
    L.append("## Files\n")
    for f, h in meta["manifest_sha256"].items():
        L.append(f"- `data/manifests/{f}` — SHA-256 `{h[:16]}…`")
    L.append("- `data/manifests/manifest_meta.json` — settings, counts and hashes")
    L.append("\nRaw parquet files are downloaded to `data/raw/` (git-ignored); the manifests reference utterances by `source_id` = split prefix + official row index at the pinned revision.\n")
    (REP / "partition_report.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
