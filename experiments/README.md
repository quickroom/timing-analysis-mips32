# Final attack robustness checks

The final repository keeps one training-only experiment beyond the main attack: a parameter sweep for the expanded final-round method. It tests threshold weights and timing filters on `t00` and `t01`, whose labels are used only to measure whether the recovered K10 matches.

| Script | Results | Purpose |
| --- | --- | --- |
| [`expanded_round_sweep.py`](expanded_round_sweep.py) | [`expanded_round_sweep_results.csv`](expanded_round_sweep_results.csv) | Compare thresholds and outlier filters for joint K10 recovery |

The sweep found exact K10 recovery on both training files for threshold weights `tau=16,32,64` with the `1.5x` and `2x` minimum-time filters. The `3x` filter failed on both. The reported blind result uses `t <= 2 * min(t)`, `tau=16`, all 120 byte pairs, and min-sum belief propagation. The blind archive is not used by this sweep.

The simple first-round reference attack is documented at the project root in [`BASELINE.md`](../BASELINE.md), with its full validation in [`VALIDATION.md`](../VALIDATION.md). It remains because it establishes the cache-line ambiguity that motivates the expanded attack.

## Alternative full-key attempts

`single_byte_final_round.py` tests an independent per-byte final-round
variance score. It gives mean K10-byte ranks of 122.125 (`t00`) and 114.0625
(`t01`) and does not recover either full key. We also reran the expanded model
with only 16 adjacent pairs and with coordinate descent on all 120 pairs; both
failed on both training keys. The retained 120-pair min-sum belief-propagation
configuration is the only tested configuration that recovers both complete K10
values. Exact candidates and outcomes are in
[`alternative_method_results.csv`](alternative_method_results.csv).

These negative results are intentional: they show that the success comes from
the joint 120-edge cache-collision constraints and global min-sum optimization,
not from an arbitrary single-byte score or a sparse/local search.
