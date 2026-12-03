# Reference first-round difference-of-means attack

The score table is [`baseline_scores.csv`](baseline_scores.csv): **16 rows × 256 numeric columns**, with no header. Row `i` is original AES key byte position `i` (0–15); column `g` is candidate byte value `g` (0–255, so column 0 is `00` and column 255 is `ff`). Values are absolute differences of mean `t`, measured in CPU cycles according to the [project FAQ](https://people.rit.edu/bbbics/622-MaG6x3Wa/). A larger score indicates a stronger timing difference for this particular test, not proof that the guess is correct.

For a byte position `i` and guess `g`, the first encryption-round table index is `pt[i] XOR g`. Assuming a 32-byte cache line aligned with the start of a four-byte-entry table, indices 0–7 share its first line. The score is

```text
abs(mean(t | (pt[i] XOR g) in 0..7)
    - mean(t | (pt[i] XOR g) not in 0..7))
```

The script [`score_baseline.py`](score_baseline.py) aggregates timing by plaintext byte value, then computes the 16 × 256 scores. Recreate the blind table with `python3 score_baseline.py`. Validate against the known original keys with `python3 score_baseline.py --validate t00.tar.gz t01.tar.gz`.

## Training check

Because a 32-byte line holds eight four-byte entries, this rule gives **identical scores to eight guesses** that differ only in their low three bits. The rank below is therefore among 32 line groups, with 1 best. The known `k` value from each training dataset supplies the true group.

| Training dataset | Ranks for byte positions 0–15 |
| --- | --- |
| `t00` | 32, 28, 19, 3, 13, 7, 18, 16, 29, 11, 10, 21, 18, 5, 1, 5 |
| `t01` | 13, 20, 21, 5, 17, 12, 22, 26, 17, 17, 8, 13, 7, 21, 23, 13 |

The true group ranks first for only one of the 32 training byte checks. This baseline does not demonstrate reliable recovery. The table alignment, cache state, and measured operation are not specified by the supplied traces; any of those can weaken this prediction. The CSV remains a reproducible reference for later methods.
