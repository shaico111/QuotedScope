"""Validate the handoff's blank review sheets and archived candidate texts."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPIC_FIELDS = ("description", "label", "status", "polarity", "timing", "evidence_span")
HEADER = [
    "item_no", "message", "n_intents",
    *(f"i{number}_{field}" for number in range(1, 4) for field in TOPIC_FIELDS),
    "naturalness", "minutes_spent", "notes",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path, header, count):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        cols, *rows = csv.reader(handle)
    require(cols == header, f"{path.name}: unexpected header")
    require(len(rows) == count, f"{path.name}: unexpected row count")
    for index, row in enumerate(rows, 1):
        require(len(row) == len(header), f"{path.name}: invalid column count on row {index}")
        require(row[0] == str(index) and bool(row[1].strip()), f"{path.name}: invalid row {index}")
        require(not any(row[2:]), f"{path.name}: annotation fields are not empty on row {index}")
    return [row[1] for row in rows]


def verify():
    sheets = [ROOT / "final20" / f"annotation_{name}.csv" for name in ("shai", "liza")]
    for sheet in sheets:
        require(sheet.read_bytes().startswith(b"\xef\xbb\xbf"), f"{sheet.name}: UTF-8 BOM missing")
    shai, liza = (read_csv(sheet, HEADER, 20) for sheet in sheets)
    require(len(set(shai)) == 20, "Final 20 contains an exact duplicate message")
    require(Counter(shai) == Counter(liza), "Reviewer sheets differ in message content")
    require(shai != liza, "Reviewer sheets have identical ordering")

    for name, count in (("pilot20_candidates.csv", 20), ("independent15_candidates.csv", 15)):
        read_csv(ROOT / "archive" / name, ["candidate_no", "message"], count)
    with (ROOT / "archive" / "screening-prompts.json").open(encoding="utf-8") as handle:
        prompts = json.load(handle)
    require(len(prompts) == 4, "Expected four archived screening prompts")
    require(all(set(prompt) == {"name", "text"} and prompt["text"].strip() for prompt in prompts),
            "Invalid screening prompt record")
    digest = sha256("\n".join(sorted(shai)).encode("utf-8")).hexdigest()
    print(f"20 shared texts, 24 columns, blank ratings, different ordering; SHA-256 {digest}")
    print("35 archived candidate rows and 4 archived prompts verified.")


if __name__ == "__main__":
    verify()
