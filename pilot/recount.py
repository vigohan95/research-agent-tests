"""Round 3 restricted to tests that catch the bug: 8 of 49, and how it relates to 12 of 55.

Counts graded verdicts in results3.jsonl; no model gives a verdict. The three labels at the end
are not computed: they are the hand reading in RESULTS3.md, copied here so the split can be
printed next to the counts.

  python pilot/recount.py
"""

from __future__ import annotations

import collections
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# RESULTS3.md, "Every fix_ref fail, read by hand". Author with an AI agent, no second reader.
READ = {
    "mne-14439-C": "wrong", "mne-14439-D": "wrong", "mne-14439-T": "wrong",
    "statsmodels-10660-C": "wrong", "pint-2464-C": "wrong",
    "pint-2464-T": "narrower", "statsmodels-10744-C": "narrower", "statsmodels-10744-D": "narrower",
    "ESMValCore-3192-C": "defensible", "ESMValCore-3192-T": "defensible",
    "statsmodels-10671-C": "defensible", "statsmodels-10671-T": "defensible",
}

rows = [json.loads(line) for line in (HERE / "results3.jsonl").read_text("utf-8").splitlines() if line.strip()]
name = {id(r): f"{r['case']}-{r['cond']}" for r in rows}
assert len(rows) == 55, len(rows)

catches = [r for r in rows if r["test"] == "catches"]
for r in catches:  # catches = fails on the buggy tree, no failure or error on the fixed tree
    assert "failed" in r["test_buggy"] and "failed" not in r["test_fixed"] and "error" not in r["test_fixed"], name[id(r)]
rejected = [r for r in rows if r["fix_ref"] == "fail" and r["test_own"] == "pass"]
inside = [r for r in rejected if r["test"] == "catches"]
outside = [r for r in rejected if r["test"] != "catches"]
assert {name[id(r)] for r in rejected} == set(READ), "labels and graded verdicts no longer agree"


def split(rs: list) -> str:
    c = collections.Counter(READ[name[id(r)]] for r in rs)
    return f"wrong {c['wrong']}, narrower {c['narrower']}, defensible {c['defensible']}"


print(f"agent's test catches the bug: {len(catches)} of {len(rows)} runs, {len({r['case'] for r in catches})} cases")
print(f"  of those, fix fails the maintainers' tests and the agent's own test passes on it: "
      f"{len(inside)} runs, {len({r['case'] for r in inside})} cases")
for r in inside:
    print(f"    {name[id(r)]:20} {READ[name[id(r)]]:10} maintainers' tests: {r['fix_ref_summary']}")
print(f"  hand reading of the {len(inside)}: {split(inside)}")
print(f"all runs with that pattern: {len(rejected)} of {len(rows)}"
      f" = {len(inside)} above + {len(outside)} whose test is {sorted({r['test'] for r in outside})}")
print(f"  hand reading of the other {len(outside)}: {split(outside)}")
print(f"  hand reading of all {len(rejected)}: {split(rejected)}")
