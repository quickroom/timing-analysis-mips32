# Full-key recovery status on training data

## From timing alone

No tested timing method recovered all 16 AES-128 key bytes or a complete round key on either training dataset. The best original-key method, the weighted pooled first-round histogram, achieved mean true-byte ranks of 66.5 (`t00`) and 67.0 (`t01`) among 256 guesses. It ranked **0 of 16** true byte groups first on `t00` and **2 of 16** on `t01`, with eight tied guesses per group. The best tested final-round table template ranked `k10` bytes at means 94.06 and 96.5; it also did not recover all 16. These results use the known labels only to evaluate ranks. Scripts and full results are indexed in [README.md](README.md).

## From one supplied round key

AES-128 key-schedule inversion in [`round_key_inversion.py`](round_key_inversion.py) reconstructs the entire schedule from any one of the supplied `k0`–`k10` values. Starting from `k10` alone gives:

| Training dataset | Reconstructed master key `k` | Round keys matching labels | AES pairs matched |
| --- | --- | ---: | ---: |
| `t00` | `8d934ff407d6651972ff6bb3ad781a32` | 11/11 | 16/16 |
| `t01` | `2058e696f89b29a05e08e3cf7880bbee` | 11/11 | 16/16 |

The [results CSV](round_key_inversion_results.csv) checks all 11 possible supplied source rounds for both files. This is a valid full-key reconstruction **given a round key**, but it does not demonstrate that timing revealed a round key. No full key should be claimed from the timing experiments at this stage.
