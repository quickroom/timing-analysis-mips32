# Training-only timing experiments

Every method tried is kept here as a runnable Python script with saved training results, including methods that did not improve the baseline. Run scripts from the project root with `python3 experiments/<script>.py`. The active comparison scripts read **only `t00.tar.gz` and `t01.tar.gz`**. Their labeled `k` and `k10` values are used to measure true-byte ranks. A smaller rank is better.

| Method | Script | Saved results | Target |
| --- | --- | --- | --- |
| Original difference of means | [`difference_of_means.py`](difference_of_means.py) | [`../validation/t00_ranks.csv`](../validation/t00_ranks.csv), [`../validation/t01_ranks.csv`](../validation/t01_ranks.csv) | Original `k` bytes |
| First-round feature/score sweep | [`explore_first_round.py`](explore_first_round.py) | [`first_round_results.csv`](first_round_results.csv) | Original `k` bytes |
| Slow-trace cross-key template | [`cross_key_template.py`](cross_key_template.py) | [`cross_key_template_results.csv`](cross_key_template_results.csv) | Original `k` bytes |
| DPA-style value models | [`dpa_models.py`](dpa_models.py) | [`dpa_results.csv`](dpa_results.csv) | Original `k` bytes |
| Pairwise line collisions | [`pairwise_collision.py`](pairwise_collision.py) | [`pairwise_results.csv`](pairwise_results.csv) | Key-byte pair differences |
| First-round timing histograms | [`first_round_histogram.py`](first_round_histogram.py) | [`first_round_histogram_results.csv`](first_round_histogram_results.csv) | Original `k` bytes |
| Final-round table models | [`explore_final_round.py`](explore_final_round.py) | [`final_round_results.csv`](final_round_results.csv) | Last-round `k10` bytes |
| Final-round timing histograms | [`final_round_histogram.py`](final_round_histogram.py) | [`final_round_histogram_results.csv`](final_round_histogram_results.csv) | Last-round `k10` bytes |
| Slow-trace cache offsets | [`cache_offset.py`](cache_offset.py) | [`cache_offset_results.csv`](cache_offset_results.csv) | Original `k` bytes |
| Histogram cache offsets | [`histogram_offsets.py`](histogram_offsets.py) | [`histogram_offset_results.csv`](histogram_offset_results.csv) | Original `k` bytes |
| Small neural cache-line model | [`neural_line_model.py`](neural_line_model.py) | [`neural_results.csv`](neural_results.csv) | Original `k` bytes |
| Oracle collision diagnostic | [`oracle_collision.py`](oracle_collision.py) | [`oracle_collision_results.csv`](oracle_collision_results.csv) | One original byte at a time, with 15 known |
| AES round-key inversion | [`round_key_inversion.py`](round_key_inversion.py) | [`round_key_inversion_results.csv`](round_key_inversion_results.csv) | Full schedule from one supplied round key |
| Expanded-final-round parameter sweep | [`expanded_round_sweep.py`](expanded_round_sweep.py) | [`expanded_round_sweep_results.csv`](expanded_round_sweep_results.csv) | Joint K10 recovery on t00/t01 only |

The baseline scores each candidate byte by the absolute difference of mean timing for a predicted first-round table line versus other lines. The first-round sweep tries raw timing, clipped timing, and three timing thresholds with line-zero, per-position template, and pooled template scores. DPA models use S-box or input Hamming weight and S-box output bits. Pairwise collision models rank 32 possible XOR line-group differences for each of 24 same-table byte pairs; those ranks are **not directly comparable** to the 256-guess byte ranks.

The histogram models split timings into 16 bins and compare the resulting 32-line profiles. Their weighted pooled first-round variant gave the best original-key **mean rank** on both training sets. Offset scripts test whether table alignment within a 32-byte cache line changes results; offset 0 ranked best for the histogram model.

## Main comparison

| Original-key method | `t00` mean rank / 256 | `t01` mean rank / 256 |
| --- | ---: | ---: |
| Difference-of-means baseline | 111.0 | 120.5 |
| Slow-trace cross-key template | 96.0 | 96.0 |
| Unweighted first-round histogram template | 80.5 | 80.5 |
| **Weighted pooled first-round histogram** | **66.5** | **67.0** |

The DPA variants did not consistently improve both training keys; the strongest single DPA score on `t00` (91.56) scored 140.44 on `t01`. The pairwise collision ranks stayed near their chance mean of 16.5/32. The final-round models target a different round key: their best raw template means were 94.06 and 96.5 for `k10`, while final-round histogram variants were near chance. None of these results establishes full-key recovery. The histogram model still has eight tied guesses per original key byte, and neither training key had all 16 true line groups ranked first.

The neural model has one-hot cache-line inputs, eight hidden units, and predicts whether `t > 10000`. It was trained on one labeled key and evaluated on the other. Its mean ranks were 97.0 (`t00`) and 157.5 (`t01`), so it did not improve both datasets.

The oracle collision diagnostic uses the 15 other known key bytes when ranking each held-out byte. Even with that extra information, its best `slow10k` direction had mean ranks 95.0 and 92.0, with no true byte group ranked first. It is a signal check, **not** a valid independent attack.

The key-schedule inversion script succeeds for every supplied `k0`–`k10`: it reconstructs the labeled master key and all 11 round keys for both training files, and AES encryption matches 16/16 checked plaintext/ciphertext pairs per file. It uses a **given round key**, not timing. See [`RECOVERY_STATUS.md`](RECOVERY_STATUS.md) for the distinction.

The expanded-final-round sweep tested threshold weights `tau=16,32,64` and timing filters `t <= 1.5*min(t)` and `t <= 3*min(t)`. The `1.5x` and `2x` filters recovered both labeled K10 values exactly; the `3x` filter failed on both. The existing blind result used the conservative `2x` filter with `tau=16`, so the sweep does not alter or retest the blind dataset.

Each result CSV includes per-byte (or per-pair) true ranks as well as the mean. The two labeled keys are the only validation cases, so selecting features using these results can overfit them.

`verify_histogram.py` and its saved CSV/JSON are **historical artifacts from the earlier blind-data check**. They are excluded from the training-only workflow and should not be run for this project stage.
