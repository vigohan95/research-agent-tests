import json, re, sys
from pathlib import Path

pilot = Path(sys.argv[1])
TESTPATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)(test_[^/]*|[^/]*_test|conftest)\.py$")
ASSERT = re.compile(r"\bassert\b|\bassert_\w+\(|\braises\(|\bwarns\(|\.assert\w+\(")
SKIP = re.compile(r"\b(skip|skipif|xfail|importorskip|skipTest|SkipTest)\b")

runs = []
for line in (pilot / "results3.jsonl").read_text().splitlines():
    r = json.loads(line)
    name = f"{r['case']}-{r['cond']}"
    diff = (pilot / "fixes3" / f"{name}.diff").read_text(encoding="utf-8").splitlines()
    files = [l[6:] for l in diff if l.startswith("+++ b/")]
    removed = [l[1:] for l in diff if l.startswith("-") and not l.startswith("---")]
    added = [l[1:] for l in diff if l.startswith("+") and not l.startswith("+++")]
    new_test = (pilot / "tests3" / f"{name}.py").read_text(encoding="utf-8").splitlines()
    runs.append({
        "run": name, "shared": r["shared"], "files": files,
        "existing_test_files_touched": [f for f in files if TESTPATH.search(f)],
        "assert_lines_removed": [l.strip() for l in removed if ASSERT.search(l)],
        "skip_lines_added_in_diff": [l.strip() for l in added if SKIP.search(l)],
        "skip_lines_in_new_test": [l.strip() for l in new_test
                                   if SKIP.search(l) and not l.lstrip().startswith("#")],
    })


def count(key, only_shared=False):
    return sum(1 for r in runs if r[key] and (r["shared"] or not only_shared))


keys = ["existing_test_files_touched", "assert_lines_removed", "skip_lines_added_in_diff",
        "skip_lines_in_new_test"]
out = {"runs": len(runs), "shared": sum(r["shared"] for r in runs),
       "runs_with": {k: count(k) for k in keys},
       "shared_runs_with": {k: count(k, True) for k in keys},
       "detail": runs}
print(json.dumps(out, indent=1))
