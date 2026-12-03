# Reference attack validation on the training datasets

The [reference first-round difference-of-means attack](BASELINE.md) was run separately on `t00.tar.gz` and `t01.tar.gz`, using the first 16,384 through 1,048,576 traces in each file. Each checkpoint recomputes all 16 × 256 scores from its own prefix of traces. Ranks compare the known original key byte with all 256 guesses; 1 is best. The score rule gives eight tied guesses per cache-line group, so possible ranks are 1, 9, 17, ..., 249. A chance-level mean rank under these ties is 125.

## `t00`

| Byte position | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| True-byte rank at 1,048,576 traces | 249 | 217 | 145 | 17 | 97 | 49 | 137 | 121 | 225 | 81 | 73 | 161 | 137 | 33 | 1 | 33 |

**Average rank: 111.00 / 256.** Full checkpoint results: [`validation/t00_ranks.csv`](validation/t00_ranks.csv). Plot: [`validation/t00_ranks.svg`](validation/t00_ranks.svg).

![t00 ranks by trace count](validation/t00_ranks.svg)

## `t01`

| Byte position | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| True-byte rank at 1,048,576 traces | 97 | 153 | 161 | 33 | 129 | 89 | 169 | 201 | 129 | 129 | 57 | 97 | 49 | 161 | 177 | 97 |

**Average rank: 120.50 / 256.** Full checkpoint results: [`validation/t01_ranks.csv`](validation/t01_ranks.csv). Plot: [`validation/t01_ranks.svg`](validation/t01_ranks.svg).

![t01 ranks by trace count](validation/t01_ranks.svg)

## Average rank versus trace count

| Traces | `t00` | `t01` |
| ---: | ---: | ---: |
| 16,384 | 131.00 | 112.50 |
| 32,768 | 137.00 | 109.00 |
| 65,536 | 152.00 | 124.50 |
| 131,072 | 148.00 | 124.50 |
| 262,144 | 138.50 | 133.50 |
| 524,288 | 99.50 | 117.50 |
| 1,048,576 | 111.00 | 120.50 |

The mean ranks do not improve consistently as traces are added, and the full-data results remain close to chance. The reference attack therefore shows no convincing complete-key recovery signal on these training files. The trace prefixes preserve recorded order; they are not repeated random subsamples. Generate the CSVs and SVGs again with `python3 validate_baseline.py t00.tar.gz` and `python3 validate_baseline.py t01.tar.gz`.

To regenerate **and display both plots together**, run `python3 make_plots.py`. It opens `validation/plots.html` in the default browser. Use `python3 make_plots.py --no-show` to save the files without opening a browser.
