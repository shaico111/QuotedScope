"""Render the draft messages as an offline, searchable comparison of the two sides."""
from html import escape
import sys

from validate import HERE, load_rows


def side(row):
    labels = [f"{x['label']} · {x['state']}" for x in row["intents"]]
    labels = labels or ["No in-scope request"]
    labels += ["Other · " + s for s in row.get("other", [])]
    return "<div><p>" + escape(row["message"]) + "</p>" + "".join(
        "<code>" + escape(label) + "</code>" for label in labels
    ) + "</div>"


def render():
    yield """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>QuotedScope | 48 diagnostic pairs</title>
<style>
body{max-width:960px;margin:3rem auto;padding:0 1rem;font:17px/1.55 system-ui;color:#18333e}
summary{padding:1rem 0;font-weight:650;cursor:pointer}details{border-top:1px solid #bdd3d4}
section{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))}
section div{padding:0 16px 16px;background:#eef6f3;margin-bottom:1rem;border-radius:8px}
code{display:block;font-size:.86em;color:#065e51;overflow-wrap:anywhere}
input{font:inherit;padding:.5em;width:min(90%,26rem);margin:.7em 0 1.6em}
</style><body><h1>QuotedScope · 48 diagnostic pairs</h1>
<p>Synthetic drafts with provisional labels. The first 12 pairs change the meaning.
The other 36 preserve the intended labels across different wordings.</p>
<label>Search by wording, topic or state<br><input type="search" id="q"></label>
<output id="count">48 pairs</output>"""
    for name in ["scope", "wording"]:
        rows = load_rows(HERE / (name + ".jsonl"))
        for first, second in zip(rows[::2], rows[1::2], strict=True):
            assert first["group_id"] == second["group_id"]
            heading = first.get("contrast") or first["intents"][0]["label"].replace("_", " ")
            title = first["group_id"] + " · " + heading
            yield (f"<details><summary>{escape(title)}</summary><section>"
                   + side(first) + side(second) + "</section></details>")
    yield """<script>
const box=document.querySelector('#q'), rows=Array.from(document.querySelectorAll('details'));
box.addEventListener('input',()=>{
  const s=box.value.trim().toLowerCase();
  for(const r of rows) r.hidden=!r.textContent.toLowerCase().includes(s);
  document.querySelector('#count').textContent=rows.filter(r=>!r.hidden).length+' of 48 pairs';
});
</script></body></html>"""


if __name__ == "__main__":
    sys.stdout.buffer.write(("\n".join(render()) + "\n").encode("utf-8"))
