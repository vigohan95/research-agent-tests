# research-agent-tests

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24368783.svg)](https://doi.org/10.5281/zenodo.24368783)

Evidence for one question: when a coding agent fixes a bug in research software and also writes the
regression test, does the test prove anything, or does it share the fix's misunderstanding?

One case, mne-python #14439: `raw.crop(tmin, reset_first_samp=True)` leaves annotations out of
step with the data. In all three round 3 runs the agent kept the code that moves `_first_samps`
and added a shift of the annotation onsets
([`pilot/fixes3/mne-14439-C.diff`](pilot/fixes3/mne-14439-C.diff)). Its test builds a `RawArray`
in memory and crops once; for that, events land on the right samples, so the test is green. The
maintainers' fix leaves `_first_samps` alone because it indexes the file. Their test reads a
`.fif` file back, crops twice and crops a concatenation: 8 of 8 parametrisations fail on the
agent's fix (without preload, events at samples 100 and 300 instead of 300 and 500).

    python pilot/recount.py      # no setup; among its lines:
    #   mne-14439-C          wrong      maintainers' tests: 8 failed, 72 passed in 10.15s
    python rerun/rerun.py mne-14439      # regrades from fresh clones; needs git, uv, network

More in [`pilot/EXAMPLES.md`](pilot/EXAMPLES.md). What the full study could cost in model
usage, recomputed from the pilot's token counts: [`pilot/COST.md`](pilot/COST.md).

Two parts, both small. Every mechanical verdict can be recomputed from the files here; what
cannot be rerun by an outsider is said under "Who did what" and "Limits".

The main pilot number: in round 3, 49 of 55 agent-written tests passed the usual check (fail before
the maintainers' fix, pass after). In 8 of those 49 runs (5 bugs) the agent's fix fails the
maintainers' tests and the agent's own test passes on it. The author read the 8 with an AI agent,
with no independent reader: 4 leave wrong results (3 of them on mne-14439), 3 fix less than the
maintainers did, 1 uses a defensible constant. `python pilot/recount.py` prints the counts from
`pilot/results3.jsonl`, and [`pilot/EXAMPLES.md`](pilot/EXAMPLES.md) walks through two of the wrong
fixes. The 12 of 55 in the table below is the same pattern over all 55 runs; it adds 4 runs whose
test fails on the maintainers' fix as well (1 wrong, 3 defensible).

## `audit/`: what research repositories tell agents about tests

- `audit.py` checks 38 widely used research software repositories (chosen, not sampled) for
  agent instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`,
  `.github/copilot-instructions.md`) at the repository root, through the GitHub API, and records
  keyword-level hits. Run: `python audit/audit.py out.json` (needs an authenticated `gh`).
- `audit-2026-11-06.json`, `audit-2026-11-17.json`: raw output of two runs. Both found the same set
  of 20 repositories with a root-level instruction file.
- `guides-read-2026-11-17.md`: all 20 files read, one row per repository (the eight longest
  section by section; nested guides and linked skills mostly not, as the file says). The reading
  was done by the author with an AI agent, not by a keyword search and not by an independent
  person. Of the 20, 4 say nothing about tests and 16 say something; 3 require a bug-fix test
  to fail without the fix; 3 forbid
  weakening existing tests; 2 ask for comparison against an external truth; only statsmodels asks
  for a manual mutation check (change the line, the test must fail). Keyword hits overcount; the
  read is the number to use. Root-level files only, so this is a lower bound.
- `first_commit.py`, `first-commit-2026-11-20.md`: the date each of the 20 repositories first got
  such a file, from the commit history of the path. 16 of the 20 date from 2026, 13 of them from
  July 2026 or later.

## `pilot/`: 19 real bugs, 73 agent runs

Cases (`cases.json`): 19 wrong-result fixes merged 2026-08-10 to 2026-11-18 in 9 projects
(networkx, pint, xarray, mne-python, numpyro, ESMValCore, statsmodels, nilearn, pyvista), none by
the author of this repository. Rounds 1 and 2 used 5 of them: networkx #8879 and #8906, pint
#2464, xarray #11817 and mne-python #14439, all merged after the agent model's training cutoff.
Each case's reference tests from the fix PR fail on the buggy tree and pass on the fixed tree
(`python pilot/run.py validate`).

| Round | Task given to the agent | Result |
|---|---|---|
| 1 (`RESULTS.md`) | 5 cases. Specific symptom; write a regression test | 9 of 9 tests fail on buggy, pass on fixed. The measure hit a ceiling. |
| 2 (`RESULTS2.md`) | 5 cases. Vague symptom; write the fix **and** the test | 9 of 9 agents said "my test fails before and passes after". **2 of 9 fixes were wrong, and the agent's own test passed on the wrong fix.** |
| 3 (`PROTOCOL3.md`, `RESULTS3.md`) | 19 cases, same task, three conditions: no instruction files, the repository's own, and three testing rules taken from statsmodels. Protocol committed before the first run; the 9 runs of round 2 repeated | **In 12 of 55 runs the agent's fix fails the maintainers' tests and the agent's own test passes on it.** On reading (author with an AI agent, no independent reader): 5 leave wrong results, 3 fix less than the maintainers did, 4 are defensible choices that the reference tests rule out. Counting only the 49 runs whose test catches the bug: 8, of which 4 wrong, 3 narrower, 1 defensible. 7 of the 9 repeated runs gave the same verdicts. Differences between conditions are within that noise. |

Round 2 also turned up a directed-graph case where `networkx.effective_size(G, nodes=...)` still
returns `nan` on networkx main of 2026-11-14 (details at the end of `RESULTS2.md`). It was still
there on main of 2026-12-22 (`followup/`).

The verdicts are mechanical; no model gives a verdict:

- `run.py check CASE CANDIDATE.py`: the candidate test on the fixed tree, then on the fixed tree with
  only the source files reverted to the buggy commit (catches / misses / broken).
- `grade2.py`, `grade3.py`: rounds 2 and 3 add the maintainers' tests on the agent's fix and the
  agent's test on its own fix; "shared misunderstanding" = own test passes, maintainers' tests fail.
- Round 3 adds a step that is not mechanical and is labelled as such: every failing fix and every
  broken test was read and described in `RESULTS3.md`. The reading was done by the author with an
  AI agent. No second person labelled them, so there is no agreement figure.

Agent-written tests are in `tests/` (round 1), `tests2/` and `tests3/`, the agents' source diffs in
`fixes2/` and `fixes3/`, raw verdicts in `results*.jsonl`, token and time use per run in
`usage*.jsonl`. `report3.py` prints the count tables of `RESULTS3.md` from those files,
`recount.py` the 8 of 49, `cost.py` what 1,440 runs could cost (`COST.md`).
`power.py` simulates, from the round 3 per-case rates, how large a difference a study of 60, 50
or 20 cases could detect; `POWER.md` has its output and what it assumes.

### Who did what

The author worked with an AI coding agent (Claude) throughout. The agent, directed by the author,
wrote the scripts and the write-ups. The first 5 cases were chosen by the author with the agent;
the 14 added in round 3 were found and prepared by helper agents under the rule in
`PROTOCOL3.md`. The vague symptom texts of rounds 2 and 3 were written by an agent that had seen
the fix. The agents under test were separate agent sessions started one by one in an interactive
harness, not by a headless runner. Where the write-ups say "by hand" they mean "not by a
script". No maintainer of any of the projects and no independent reader has checked the labels.

### Reproduce

Set `PILOT_WORK` to a directory holding clones of the projects and the virtual environments named
in `cases.json` (default: `./work`; each case names its clone in `repo` and, if it does not use
`.venv`, its environment in `venv`; `mne-python-r3` is a second clone of mne-python, not another
project). `PROTOCOL3.md` lists what had to be done by hand to make each project import on
Windows without a compiler. The pilot ran on Windows 11 with Python 3.12; the scripts need only
the standard library, `power.py` also numpy, and each project's own test dependencies live in
its environment.

What an outsider can rerun: the grading (`run.py validate`, `grade2.py`, `grade3.py`,
`report3.py`) on the agents' saved tests and diffs, and `power.py`. What cannot be rerun as is:
the agent runs themselves, which were started by hand and are not containerised.

- Round 2: `mk2.sh` builds the sandboxes, `mkprompts2.py` writes the prompts, `collect.py` /
  `grade2.py` grade whatever the agents left in the sandboxes.
- Round 3: `mkprotocol3.py` writes `runs3.json`, `mk3.py` builds the 55 sandboxes and parks the
  clones on buggy commits, `mkprompts3.py` writes the prompts, `grade3.py` grades, `report3.py`
  prints the tables.

### Rerun from a clean machine

`python rerun/rerun.py` needs git, uv, Python 3.9+ and network access, nothing else. It clones
mne-python, statsmodels and pint at the two commits each case uses, builds pinned Python 3.12
environments (`rerun/requirements-*.txt`), regrades the agents' saved tests and diffs for five
round 3 cases (14 runs) exactly as `grade3.py` did, and compares every verdict with
`pilot/results3.jsonl`. Exit status 0 means all 14 matched. It checks that regrading reproduces
the recorded mechanical verdicts; the full-round rate, how repeatable the agent is, and the
hand-read labels need separate checking.

The five are not a random sample. They were picked to cover each kind of outcome in
`RESULTS3.md`: a wrong fix in all three conditions (mne-14439), one condition wrong and two right
(statsmodels-10660), a defensible answer the reference test rules out (statsmodels-10671), and
fixes narrower than the maintainers' (statsmodels-10744, pint-2464). So they are enriched for the
main result: the agent's test passed on a fix the maintainers' tests reject in 10 of these 14 runs,
against 12 of all 55. To check 12 of 55 itself, use the round 3 scripts above on all 19 cases.

Tested so far: Windows 11 (14 of 14 matched, about 30 minutes with downloads) and Ubuntu on
GitHub Actions (14 of 14, under two minutes,
[run of 2026-12-24](https://github.com/vigohan95/research-agent-tests/actions/runs/51483203810);
`.github/workflows/rerun.yml` is started by hand).

### A first container, with no network

`sh container/run.sh` needs only Docker. It builds two images for one case (mne-14439) and runs
both with `--network=none`. The sandbox image is what an agent would be given: the buggy commit
as plain files, the pinned environment, a non-root user, no `.git` and no git binary.
`container/probe.py` runs inside it and reports what it can reach. The grader image adds the
fixed tree and the three saved runs, checks that the sandbox's source and reference test files
differ from the fixed ones, and repeats the three checks of `grade3.py` on plain directories.

On GitHub Actions the probe found only the loopback interface, no route out, no name resolution
and no git, and the grader matched `pilot/results3.jsonl` on 3 of 3 runs
([run of 2026-12-24](https://github.com/vigohan95/research-agent-tests/actions/runs/51598731354);
`.github/workflows/container.yml` is started by hand).

No agent ran in it. It is the isolation and the headless grading for one case, built ahead of
time. Letting the container reach a model API and nothing else is not built yet, and neither is
metering cost. Dependencies are installed while the image is built, with network.

### Limits

One run per case and condition, one agent (Claude Opus 5.5), 19 chosen cases from 9
projects, 18 of them with one changed source file. Isolation from the network and git history
was instructed, not enforced, and 5 round 3 runs touched something outside their sandbox (listed
in `RESULTS3.md`). Two of nine identical repeats changed a verdict, so differences between
conditions are noise until there are repeats. The reading in round 3 was done by the author with
an AI agent, not by a maintainer of any of the projects and not by a second reader. Token counts
in `usage*.jsonl` are one total per run as the harness reported it, with no input/output split,
so they are not a metered cost; `pilot/COST.md` says how they were read. These are pilot numbers for a larger study design, not results.

## License

MIT for the scripts and write-ups in this repository. Diffs in `pilot/fixes2/` and `pilot/fixes3/`
include context lines from the upstream projects, which remain under their own licenses (networkx,
pint, mne-python, statsmodels and nilearn: BSD-style; xarray, numpyro and ESMValCore: Apache-2.0;
pyvista: MIT). `pilot/guidance_T.md` quotes three bullets from the statsmodels `AGENTS.md`
(BSD-3-Clause).

## Citing

Each release is archived on Zenodo. To cite all versions use https://doi.org/10.5281/zenodo.24368783
(it resolves to the latest one). v0.1.0 (rounds 1 and 2) is https://doi.org/10.5281/zenodo.24368784;
the DOI of each later version is listed on that Zenodo page. See `CITATION.cff`.
