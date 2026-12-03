# Final attack robustness checks

The final repository keeps one training-only experiment beyond the main attack: a parameter sweep for the expanded final-round method. It tests threshold weights and timing filters on `t00` and `t01`, whose labels are used only to measure whether the recovered K10 matches.

| Script | Results | Purpose |
| --- | --- | --- |
| [`expanded_round_sweep.py`](expanded_round_sweep.py) | [`expanded_round_sweep_results.csv`](expanded_round_sweep_results.csv) | Compare thresholds and outlier filters for joint K10 recovery |

The sweep found exact K10 recovery on both training files for threshold weights `tau=16,32,64` with the `1.5x` and `2x` minimum-time filters. The `3x` filter failed on both. The reported blind result uses `t <= 2 * min(t)`, `tau=16`, all 120 byte pairs, and min-sum belief propagation. The blind archive is not used by this sweep.

The simple first-round reference attack is documented at the project root in [`BASELINE.md`](../BASELINE.md), with its full validation in [`VALIDATION.md`](../VALIDATION.md). It remains because it establishes the cache-line ambiguity that motivates the expanded attack.
