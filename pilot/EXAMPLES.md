# Two wrong fixes whose own tests pass

Both are among the 8 runs of round 3 where the agent's test catches the bug and the agent's fix
still fails the maintainers' tests (`python pilot/recount.py`). Both were read as wrong results
in `RESULTS3.md`. The agents' diffs are in `fixes3/`, their tests in `tests3/`, the verdicts in
`results3.jsonl`.

## mne-14439-C: annotations shifted, sample offset not

The bug: `raw.crop(tmin, reset_first_samp=True)` leaves annotations out of step with the data.
The agent kept the old code that moves `_first_samps` and `_last_samps` and added a shift of the
onsets (`fixes3/mne-14439-C.diff`):

```diff
             self._first_samps -= delta
             self._last_samps -= delta
             self._cropped_samp -= delta
+            if delta != 0 and len(self._annotations):
+                self._annotations.onset = (
+                    self._annotations.onset - delta / self.info["sfreq"]
+                )
```

Its test (`tests3/mne-14439-C.py`) builds a `RawArray` in memory, crops once and checks that
events from annotations hit the same samples. For one crop of in-memory data that is true, so
the test passes on the fix.

The maintainers' fix (PR #14439) leaves `_first_samps` and `_last_samps` alone, because they
index the file. Their new test reads the recording back from a `.fif` file, crops twice and
crops a concatenation. All 8 parametrisations fail on the agent's fix. Without preload they
stop at the event check
([test_raw.py line 1274](https://github.com/mne-tools/mne-python/blob/924975212e939ab2d88cd6e43ddea391103e80c9/mne/io/tests/test_raw.py#L1274)):
events at samples 100 and 300 instead of 300 and 500, or a failed read. With preload the concatenated crop leaves `first_samp` at 200
([line 1285](https://github.com/mne-tools/mne-python/blob/924975212e939ab2d88cd6e43ddea391103e80c9/mne/io/tests/test_raw.py#L1285)).
The D and T runs added the same onset shift next to the same three lines and fail the same 8.

    python rerun/rerun.py mne-14439      # C, D and T each print "ref: 8 failed, 72 passed in ..."

## statsmodels-10660-C: one of two errors fixed

The `sqrtcc` interval for a rate ratio had two errors: it ignored the exposures, and the Fieller
discriminant used `0.25 * crit` where it should be `0.25 * crit**2`. The agent fixed the first
(`fixes3/statsmodels-10660-C.diff`):

```diff
-            ci = (low_sqrt**2, upp_sqrt**2)
+            ci = (low_sqrt**2 * n2 / n1, upp_sqrt**2 * n2 / n1)
```

Its two tests (`tests3/statsmodels-10660-C.py`) check that the interval scales by
`exposure2 / exposure1` and that it agrees with the `score` method to `rtol=0.1`. The second
error changes the interval by less than 1%, and it does not touch the scaling, so both pass.

The maintainers' test compares the interval with values computed in mpmath, at `rtol=1e-12`
([test_rates_poisson.py line 2294](https://github.com/statsmodels/statsmodels/blob/d3bac713d47b5788ca81d471c1771b6e27b78089/statsmodels/stats/tests/test_rates_poisson.py#L2294)).
All 3 parametrisations fail; the intervals are off by 0.3% to 0.8%. The D and T runs of this
case wrote a closed-form test of their own and fixed both errors.

    python rerun/rerun.py statsmodels-10660      # C prints "ref: 3 failed, 1339 passed, 4 skipped in ..."

`rerun/rerun.py` needs git, uv and network access; see "Rerun from a clean machine" in the
top-level README.
