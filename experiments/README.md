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

## Profiled and DPA-style methods

The following scripts implement the other method families suggested for this
project. They read only `t00.tar.gz` and `t01.tar.gz` and use the supplied keys
only to report validation ranks:

| Script | Output | Method |
| --- | --- | --- |
| `dpa_models.py` | `dpa_results.csv` | Timing DPA/CTA-style S-box HW, input HW, and bit models |
| `cross_key_template.py` | `cross_key_template_results.csv` | Leave-one-key-out cache-line template attack |
| `neural_line_model.py` | `neural_results.csv` | Small NumPy MLP over cache-line timing features |
| `single_byte_final_round.py` | `t00_single_byte_final_round.json`, `t01_single_byte_final_round.json` | Independent K10 byte scoring |

The DPA, template, and MLP methods improve some individual ranks but none
recovers a complete round key on both files. Their exact ranks are retained so
the report can distinguish exploratory methods from the successful joint
attack. Hardware and source-code assumptions are documented in
[`METHOD_AUDIT.md`](../METHOD_AUDIT.md).

## Training timing filter comparison

[`timing_filter_comparison.py`](timing_filter_comparison.py) compares the
recorded durations in `t00.tar.gz` and `t01.tar.gz`. Each archive has 1,048,576
measurements. The analysis uses the `t` field in CPU cycles and preserves
recording order. Only the two training archives are opened.

| Filter | t00 retained | t01 retained | t00 IQR (cycles) | t01 IQR (cycles) |
| --- | ---: | ---: | ---: | ---: |
| None | 1,048,576 (100%) | 1,048,576 (100%) | 5,260 | 5,254 |
| `t < 10,000` | 598,568 (57.08%) | 597,610 (56.99%) | 320 | 325 |
| `t < 18,000` | 1,045,603 (99.72%) | 1,045,584 (99.71%) | 5,253 | 5,246 |
| `t <= 1.5 × min(t)` | 598,377 (57.07%) | 597,456 (56.98%) | 320 | 324 |
| `t <= 2 × min(t)` | 724,241 (69.07%) | 764,366 (72.90%) | 438 | 528 |
| `t <= 3 × min(t)` | 1,045,713 (99.73%) | 1,045,737 (99.73%) | 5,253 | 5,246 |

The 10,000-cycle cutoff and the 1.5× minimum cutoff select nearly the same
lower-latency population in both recordings. Their retained sets differ by 191
measurements on `t00` and 154 on `t01`. The 18,000-cycle and 3× minimum cutoffs
trim the high tail while leaving the central spread close to its original
value. The 2× minimum cutoff retains 69.07% of `t00` and 72.90% of `t01`, with
retention varying across blocks from 63.9% to 72.1% and 70.1% to 76.0%,
respectively.

The last-quarter unfiltered median was 1 cycle lower than the first-quarter
median on `t00` and 2 cycles lower on `t01`. Local variation was larger. The
5th-to-95th percentile span of the 4,096-trace block medians was about 28 and
30 cycles, respectively. Every block is defined before filtering so the time
windows remain comparable. These are descriptive measurements of timing and
sample selection. A narrower distribution alone gives no evidence of reduced
secret-dependent leakage.

From the repository root, with NumPy installed and both archives one directory
above the repository, run the following command. Pass a different `--data-dir`
if the archives are stored elsewhere.

```sh
python3 experiments/timing_filter_comparison.py --data-dir ..
```

[`timing_filter_results.json`](timing_filter_results.json) contains the exact
cutoffs, retained counts, timing percentiles, median absolute deviations,
quarter medians, and retained counts and medians for every raw block.
