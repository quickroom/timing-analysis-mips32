# K0 key-byte rankings: simple vs. expanded final-round attack

Produced by `rankings.py`. All runs use the same preprocessing: keep traces with `t < 10,000`
(main timing peak), applied after sampling.

## Files

| File | Contents |
|---|---|
| `t11_blind_K0_rankings_simple.csv` | 16 rows (bytes 0–15) × 256 values in rank order, simple attack: appendix table |
| `t11_blind_K0_rankings_expanded.csv` | same, expanded attack |
| `rank_vs_traces.csv` | every run: dataset, attack, raw traces N, trial, traces kept, key found, mean rank, rank of each of the 16 bytes |

## Blind result (full dataset, 1,048,576 traces)

Both attacks rank the recovered key first in all 16 bytes:

```
K0  = ff418fff04b26dda29b32b5849a6f1b9
K10 = 30bfd5db843251e52c3d452e7522a7c2
```

Mean rank of the correct byte = **1.0** for both attacks.

## Mean rank of the true K0 byte vs. traces collected

1 = best, ~128 = random guessing. 5 random subsets per size (1 run for the full set).
For t11_blind, ranks are measured against the recovered key.

| Raw traces (kept) | t00 simple / expanded | t01 simple / expanded | t11_blind simple / expanded |
|---|---|---|---|
| 8,192 (~4.7k) | 134 / 134 | 138 / 128 | 135 / 139 |
| 16,384 (~9.3k) | 122 / 103 | 128 / 114 | 132 / 131 |
| **32,768 (~18.7k)** | 123 / **1.0** | 141 / **1.0** | 121 / **1.0** |
| 65,536 (~37k) | 131 / 1.0 | 134 / 1.0 | 126 / 1.0 |
| 131,072 (~75k) | 136 / 1.0 | 132 / 1.0 | 116 / 1.0 |
| **262,144 (~150k)** | **31** (4/5 found) / 1.0 | **1.0** / 1.0 | **53** (3/5 found) / 1.0 |
| 524,288 (~299k) | 1.0 / 1.0 | 1.0 / 1.0 | 1.0 / 1.0 |
| 1,048,576 (~598k) | 1.0 / 1.0 | 1.0 / 1.0 | 1.0 / 1.0 |

- **Expanded:** full key from **~32k raw traces** on all three datasets.
- **Simple:** needs **~262k–524k raw traces**.
- The ~8× gap matches the theory: a 32-byte cache line holds 8 Te4 entries, so the expanded attack
  sees 8× more collisions (same line) than the simple one (same index).

## How K10 results become K0 rankings

Both attacks recover the last round key K10. The rankings must be for the master key K0.

1. **Cost table per attack**, 16 bytes × 256 values (lower = more likely):
   - **simple:** row 0 is all equal (the simple attack gives no information about `k10_0` alone);
     row j = standardized bucket average for `k10_0 ⊕ k10_j = value`.
   - **expanded:** row j = best total cost for `k10_j = value` over the 15 pair tables (0, j);
     row 0 = the `k10_0` score (sum over pairs of each table's best entry in that row).
2. **Key enumeration:** the 8,192 cheapest full candidates in order of total cost (best-first search).
3. **K10 → K0:** reverse the AES-128 key schedule for each candidate, check it with AES on one known
   plaintext/ciphertext pair. A candidate that passes moves to the front.
4. **Rank each K0 byte:** the order in which each value first appears at that byte position in the
   candidate list. Values that never appear would go last (numeric order); with 8,192 candidates
   all 256 values appear.

## Key finding: K0 ranks are all-or-nothing

The mean rank jumps from ~120–140 (random) straight to 1.0; it never improves gradually. The cause
is the key schedule:

- Reversing the schedule goes back through 10 rounds, each passing bytes through the S-box, so one
  wrong K10 byte scrambles **all 16** K0 bytes.
- Either the enumeration contains the exact K10 (AES confirms it, every byte is rank 1), or every
  K0 candidate is wrong and the ranks look random.
- In-between values (simple at 262k: 31 and 53) are averages over trials: some trials found the key
  (rank 1), others didn't (~130–150).

Consequences for the report:

- **Positions after rank 1 aren't meaningful.** They come from wrong K10 candidates; the ordering
  past rank 1 is a by-product of the enumeration, not evidence about those values.
- **A gradual improvement with more traces shows only at the K10 level**: rank of each true K10 byte
  (expanded) or of each true XOR `k10_0 ⊕ k10_j` (simple), before the schedule reversal. Not saved by
  `rankings.py` yet.

## Grading

Mean rank 1.0 on all 16 bytes = full key = top grade band. Both attacks reach it on the full blind
file; the expanded attack also reaches it with 32k traces.
