# Improved timing method versus baseline

The original [baseline script](score_baseline.py), [score table](baseline_scores.csv), and [validation](VALIDATION.md) remain available. The improved method is in [`score_improved.py`](score_improved.py), and its blind-data 16 × 256 table is [`improved_scores.csv`](improved_scores.csv). Both methods score the **original AES key bytes** and have eight-way ties because the predicted first-round cache line depends on the upper five bits of each byte guess.

## Method

For each trace, replace the raw timing with a binary feature: `slow = (t > 10000)`. The threshold separates the common short-timing cluster from the longer cluster in the training data; `t` is measured in CPU cycles according to the [project FAQ](https://people.rit.edu/bbbics/622-MaG6x3Wa/). For each byte position and each of the 32 predicted first-round table lines, estimate the fraction of slow traces. Center these 32 rates by their mean to make a profile.

To validate `t00`, build a profile using the **known key of `t01`** and score each of 256 key-byte guesses on `t00` by the dot product of its candidate profile with the `t01` profile. Reverse the roles to validate `t01`. To score the blind data, average the two training profiles and correlate each blind candidate profile with the average. Higher scores rank first. The method assumes the tables begin on 32-byte cache-line boundaries, as the baseline does.

## Full-data results

| Dataset | Baseline mean true-byte rank | Improved mean true-byte rank | Change | Bytes better / worse |
| --- | ---: | ---: | ---: | ---: |
| `t00` | 111.0 | **96.0** | 15.0 places better | 6 / 10 |
| `t01` | 120.5 | **96.0** | 24.5 places better | 9 / 7 |

Ranks are among 256 guesses, with 1 best. A chance-level mean under the eight-way ties is 125. The exact improved ranks for every byte are in [`validation/comparison.csv`](validation/comparison.csv). The baseline ranks are in [`validation/t00_ranks.csv`](validation/t00_ranks.csv) and [`validation/t01_ranks.csv`](validation/t01_ranks.csv).

![Baseline versus improved true-byte ranks](validation/method_comparison.svg)

The method improves the **mean** rank for both training keys, but not every byte. The two leave-one-key-out ranks are identical byte by byte because correlating these two profiles is symmetric. They therefore provide limited independent evidence. The threshold and method were chosen after examining these same two training files, so the blind score table is an unverified prediction, not a recovered key.

Run `python3 score_improved.py` to regenerate the improved scores and validation comparison. Run `python3 make_plots.py` to regenerate and display the baseline plots plus the comparison plot in one browser page. `python3 make_plots.py --no-show` saves them without opening a browser.

The other tried methods and their full training ranks are preserved in the [`experiments` directory](experiments/README.md).

Later **training-only** experiments found a stronger weighted timing-histogram model with mean original-key byte ranks of 66.5 on `t00` and 67.0 on `t01`. Its script and the failed alternatives, including DPA and a small neural model, are indexed in the experiments directory. This result is still far from full-key recovery; the current project stage is restricted to training-dataset evaluation.
