"""Rerun the round 3 grading of five cases from a clean machine.

Needs git, uv and network access. Nothing else is assumed: the script clones the
three projects at the two commits each case uses, builds pinned Python 3.12
environments with uv, then regrades the agents' saved tests (pilot/tests3/) and
source diffs (pilot/fixes3/) exactly as pilot/grade3.py did, and compares every
verdict with pilot/results3.jsonl.

This regrades saved agent output. It does not run any agent again.

  python rerun/rerun.py                    # all 14 runs of the five cases
  python rerun/rerun.py mne-14439          # one case
  python rerun/rerun.py --work /tmp/rr     # where clones and envs go (default rerun/work)

Exit status 0 means every verdict matched.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "pilot"
sys.path.insert(0, str(PILOT))
import run  # noqa: E402  pilot/run.py: set_tree, pytest, run_both, py_for

# mne-14439: the wrong fix all three conditions made. statsmodels-10660: C wrong, D and T right.
# statsmodels-10671: a defensible answer the reference test rules out. statsmodels-10744 and
# pint-2464: fixes narrower than the maintainers' (pint-2464-C also wrong).
CASES = ["mne-14439", "statsmodels-10660", "statsmodels-10671", "statsmodels-10744", "pint-2464"]
REQS = {".venv": "requirements-main.txt", ".venv-statsmodels": "requirements-statsmodels.txt"}
# statsmodels is imported from the clone; its compiled modules come from this wheel, as in the
# pilot (PROTOCOL3.md). The Cython sources that changed since are not on these cases' paths.
STATSMODELS_WHEEL = "statsmodels==0.15.0"
KEYS = ("test", "fix_ref", "test_own", "shared")
# The 14 runs of those cases in pilot/results3.jsonl. Checked so a short or edited results file
# cannot make the script pass on fewer runs.
RUNS = 14


def sh(*args: str, cwd: Path | None = None) -> None:
    subprocess.run(args, cwd=cwd, check=True)


def clone(work: Path, case: dict) -> Path:
    repo = work / case["repo"]
    url = case["url"].split("/pull/")[0] + ".git"
    if not (repo / ".git").exists():
        repo.mkdir(parents=True, exist_ok=True)
        sh("git", "init", "-q", str(repo))
        sh("git", "-C", str(repo), "remote", "add", "origin", url)
    have = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", case["buggy"]],
                          capture_output=True).returncode == 0
    if not have:
        sh("git", "-C", str(repo), "fetch", "-q", "--depth", "1", "origin", case["fixed"], case["buggy"])
    run.set_tree(repo, case, "fixed")
    return repo


def venv(work: Path, name: str) -> str:
    env = work / name
    if not env.exists():
        sh("uv", "venv", "-q", "--python", "3.12", str(env))
    python = run.py_for(work, {"venv": name})
    sh("uv", "pip", "install", "-q", "--python", python, "--only-binary", ":all:",
       "-r", str(Path(__file__).parent / REQS[name]))
    return python


def statsmodels_binaries(python: str, repo: Path) -> None:
    if (repo / "statsmodels" / "_version.py").exists():
        return
    with tempfile.TemporaryDirectory() as tmp:
        sh("uv", "pip", "install", "-q", "--python", python, "--no-deps", "--only-binary", ":all:",
           "--target", tmp, STATSMODELS_WHEEL)
        src = Path(tmp) / "statsmodels"
        for f in [*src.rglob("*.so"), *src.rglob("*.pyd"), src / "_version.py"]:
            dest = repo / "statsmodels" / f.relative_to(src)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)


def failed(summary: str) -> int:
    m = re.search(r"(\d+) failed", summary)
    return int(m.group(1)) if m else 0


def grade(work: Path, case: dict, name: str) -> dict:
    """pilot/grade3.py's grade(), with the agent's edits taken from the saved diff."""
    python = run.py_for(work, case)
    repo = work / case["repo"]
    cand = PILOT / "tests3" / f"{name}.py"
    diff = PILOT / "fixes3" / f"{name}.diff"
    dest = repo / case["test_dir"] / run.CANDIDATE_NAME
    rel = str(dest.relative_to(repo))
    row = {}
    try:
        shutil.copyfile(cand, dest)
        r = run.run_both(python, repo, case, [rel])
        row["test"] = r["verdict"]
        run.set_tree(repo, case, "buggy")
        dest.unlink()
        if diff.read_text("utf-8").strip():
            sh("git", "-C", str(repo), "apply", str(diff))
        ref = run.pytest(python, repo, case["ref_tests"])
        row["fix_ref"] = "pass" if ref["exit"] == 0 else "fail"
        row["fix_ref_summary"] = ref["summary"]
        row["fix_ref_exit"] = ref["exit"]
        shutil.copyfile(cand, dest)
        own = run.pytest(python, repo, [rel])
        row["test_own"] = "pass" if own["exit"] == 0 else "fail"
        row["test_own_exit"] = own["exit"]
    finally:
        dest.unlink(missing_ok=True)
        run.set_tree(repo, case, "fixed")
        sh("git", "-C", str(repo), "clean", "-fdq")  # files the diff added; ignored ones stay
    row["shared"] = row["test_own"] == "pass" and row["fix_ref"] == "fail"
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="*", default=CASES)
    ap.add_argument("--work", default=str(Path(__file__).parent / "work"))
    a = ap.parse_args()
    work = Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    expected = {}
    for line in (PILOT / "results3.jsonl").read_text("utf-8").splitlines():
        r = json.loads(line)
        expected[f"{r['case']}-{r['cond']}"] = r

    t0 = time.time()
    rows, bad = [], 0
    for cid in a.cases:
        case = run.CASES[cid]
        repo = clone(work, case)
        python = venv(work, case.get("venv", ".venv"))
        if case["repo"] == "statsmodels":
            statsmodels_binaries(python, repo)
        for name in sorted(k for k in expected if k.rsplit("-", 1)[0] == cid):
            got, want = grade(work, case, name), expected[name]
            diffs = [k for k in KEYS if got[k] != want[k]]
            if failed(got["fix_ref_summary"]) != failed(want["fix_ref_summary"]):
                diffs.append("failed-count")
            if got["fix_ref_exit"] > 1 or got["test_own_exit"] > 1:  # pytest error, not a verdict
                diffs.append("pytest-error")
            bad += bool(diffs)
            print(f"{name:22} test={got['test']:8} fix_ref={got['fix_ref']:4} own={got['test_own']:4} "
                  f"shared={str(got['shared']):5} {'ok' if not diffs else 'DIFFERS: ' + ','.join(diffs)}"
                  f" | ref: {got['fix_ref_summary']}", flush=True)
            rows.append({"run": name, **got, "matches": not diffs})

    if a.cases == CASES and len(rows) != RUNS:
        print(f"expected {RUNS} runs, graded {len(rows)}")
        bad += 1
    if not rows:
        print("no runs graded")
        bad += 1

    out = Path(a.work) / "rerun.jsonl"
    meta = {"platform": platform.platform(), "python_host": platform.python_version(),
            "minutes": round((time.time() - t0) / 60, 1), "runs": len(rows), "differ": bad}
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(meta) + "\n")
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"{len(rows) - bad}/{len(rows)} runs match pilot/results3.jsonl ({meta['minutes']} min); "
          f"written to {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
