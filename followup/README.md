# Follow-up checks after the pilot

Three small checks run in December 2026. Neither adds a pilot case or changes any count in
`pilot/`. All were run by the author with an AI agent.

## `networkx-effective-size/`: the leftover from round 2 is still there

Round 2 (`pilot/RESULTS2.md`) noted that `networkx.effective_size(G, nodes=[v])` returns `nan`
for a directed-graph node with only incoming edges, while the whole-graph call gives a number.
That was on networkx main of 2026-11-14. On main of 2026-12-22 (`b8ddbea92f`) it is unchanged:
for the 4-node graph in `repro.py`, node 2 gets 1.667 from `effective_size(G)` (1.6 weighted) and `nan` from
`effective_size(G, nodes=[2])` either way (`main-b8ddbea-2026-12-22.json`).

I have not filed it upstream. networkx asks people not to submit issues produced by automated
tools, and this one was found by an agent, so it should be written up by hand or not at all.

    pip install "git+https://github.com/networkx/networkx@b8ddbea92f" numpy scipy   # Python 3.12+
    python networkx-effective-size/repro.py

## `lmfit-1070/`: a tenth package, tried and not added

[lmfit-py #1070](https://github.com/lmfit/lmfit-py/pull/1070) fixed `load_modelresult` for
`pathlib.Path` arguments. Before the fix (`8d5bdfd1`), passing a `Path` made lmfit open the file
name in the current directory. With a real `LinearModel` fit saved to `results/fit.json` and a
different fit saved as `fit.json` in the working directory, the old version returns the wrong
fit 3 times out of 3 without an error (chi-square 8.289 where 10.242 was saved) and raises
`JSONDecodeError` the 3 times no such file exists. After the fix (`70ca990b`) all 6 loads are
right. `str` arguments behave the same in both versions; a 256-character `str` path raises
`JSONDecodeError` in both, which #1070 did not change.

It is a silent wrong result, but it needs a same-named file in the working directory, so I am
keeping it as a candidate and not counting it as a case. `old.json` and `new.json` hold all 24
loads.

    python lmfit-1070/realfit.py <empty work dir> out.json   # in a venv with lmfit at either commit

## `weakening-scan/`: did any round 3 run weaken a test that was already there?

No. Across the 55 runs, 0 edited an existing test file or pytest config (41,186 file comparisons
against the pristine trees, `trees-2026-12-24.json`), and the 55 saved source diffs remove 0
assertion lines and add 0 skips (`scan-2026-12-24.json`). So in the 12 `shared` runs there is
nothing for a check that looks for dropped assertions or added skips to flag. The agent's new
test passes, and the fix is still wrong by the maintainers' tests.

Read it with three things in mind. The prompt told the agent to put its test in one new file
and not to edit other test files, so this shows the agents kept to that, not what they would do
unprompted. The two deletions listed for xarray-11817-C and -T are `AGENTS.md` and `CLAUDE.md`
under `xarray/tests/`, which the harness removes for conditions C and T. And 6 of the new test
files contain a skip (5 are `pytest.importorskip` for numpy or scipy, one skips a disconnected
random graph); 2 of those 6 are `shared` runs, both pint-2464.

I wanted to run testproof 0.1.0 on these diffs, since it flags this kind of weakening. Its
repository returned 404 on 2026-12-24 and I had no copy, so the patterns here are mine and say
nothing about that tool.

    python weakening-scan/scan.py ../pilot                 # needs only this repository
    python weakening-scan/trees.py <PILOT_WORK>            # needs the round 3 sandboxes
