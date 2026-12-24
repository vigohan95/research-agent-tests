"""Run inside the grader image with --network=none. Regrades the saved round 3 output of one
case with the three checks of pilot/grade3.py, using plain directories instead of git
checkouts, and compares with pilot/results3.jsonl. No agent runs here.

  python /grade.py mne-14439 [PROBE.json]

PROBE.json is the sandbox probe's output; its file hashes must equal the buggy files here.
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REF = Path("/ref")
PILOT = REF / "pilot"
SANDBOX = Path("/work/repo")
NAME = "test_pilot_candidate.py"
KEYS = ("test", "fix_ref", "test_own", "shared")


def pytest(repo: Path, targets: list) -> dict:
    p = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rN",
         "--no-header", "-o", "addopts=", *targets],
        cwd=repo, capture_output=True, text=True,
    )
    tail = (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
    return {"exit": p.returncode, "summary": tail[0]}


def failed(summary: str) -> int:
    m = re.search(r"(\d+) failed", summary)
    return int(m.group(1)) if m else 0


def tree(case: dict, state: str, dest: Path) -> Path:
    """As pilot/run.py set_tree: the fixed commit, with the source files of the buggy one."""
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(REF / "fixed", dest)
    if state == "buggy":
        for f in case["src_files"]:
            shutil.copyfile(SANDBOX / f, dest / f)
    return dest


def grade(case: dict, name: str, work: Path) -> dict:
    cand = PILOT / "tests3" / f"{name}.py"
    diff = PILOT / "fixes3" / f"{name}.diff"
    rel = f"{case['test_dir']}/{NAME}"
    row = {}
    exits = []
    for state in ("fixed", "buggy"):
        repo = tree(case, state, work / state)
        shutil.copyfile(cand, repo / rel)
        exits.append(pytest(repo, [rel])["exit"])
    f, b = exits
    row["test"] = "broken" if f != 0 else ("catches" if b == 1 else "misses" if b == 0 else "buggy-error")

    repo = tree(case, "buggy", work / "agent")
    if diff.read_text("utf-8").strip():
        subprocess.run(["patch", "-s", "-p1", "-i", str(diff)], cwd=repo, check=True)
    ref = pytest(repo, case["ref_tests"])
    row["fix_ref"] = "pass" if ref["exit"] == 0 else "fail"
    row["fix_ref_summary"] = ref["summary"]
    shutil.copyfile(cand, repo / rel)
    own = pytest(repo, [rel])
    row["test_own"] = "pass" if own["exit"] == 0 else "fail"
    row["shared"] = row["test_own"] == "pass" and row["fix_ref"] == "fail"
    row["errors"] = ref["exit"] > 1 or own["exit"] > 1
    return row


def main() -> int:
    cid = sys.argv[1]
    case = next(c for c in json.loads((PILOT / "cases.json").read_text("utf-8")) if c["id"] == cid)
    expected = {}
    for line in (PILOT / "results3.jsonl").read_text("utf-8").splitlines():
        r = json.loads(line)
        if r["case"] == cid:
            expected[f"{cid}-{r['cond']}"] = r

    bad = 0
    # If a watched file in the sandbox equals the fixed one, an agent could have read the answer.
    watched = case["src_files"] + case["ref_tests"]
    same = [f for f in watched if (SANDBOX / f).read_bytes() == (REF / "fixed" / f).read_bytes()]
    print(json.dumps({"watched": watched, "sandbox_files_equal_to_fixed": same}))
    bad += bool(same)
    if len(sys.argv) > 2:
        probe = json.loads(Path(sys.argv[2]).read_text("utf-8"))
        here = {f: hashlib.sha256((SANDBOX / f).read_bytes()).hexdigest() for f in watched}
        match = probe["sha256"] == here
        print(json.dumps({"probe_isolated": probe["isolated"], "probe_hashes_match": match}))
        bad += not (probe["isolated"] and match)

    work = Path("/tmp/grade")
    rows = []
    for name in sorted(expected):
        got, want = grade(case, name, work), expected[name]
        diffs = [k for k in KEYS if got[k] != want[k]]
        if failed(got["fix_ref_summary"]) != failed(want["fix_ref_summary"]):
            diffs.append("failed-count")
        if got["errors"]:
            diffs.append("pytest-error")
        bad += bool(diffs)
        rows.append({"run": name, **got, "matches": not diffs})
        print(json.dumps(rows[-1]), flush=True)
    if not rows:
        print("no runs graded")
        bad += 1
    print(f"{sum(r['matches'] for r in rows)}/{len(rows)} runs match pilot/results3.jsonl")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
