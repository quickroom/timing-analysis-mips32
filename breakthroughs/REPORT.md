# AES timing-attack breakthrough report

## Scope

This folder records the strongest reproducible result from the supplied AES timing project. All active experiments use only `t00.tar.gz` and `t01.tar.gz`, as requested. The JSON data contains the plaintext, ciphertext, timing, original key `k`, and expanded AES-128 round keys `k0` through `k10` for these training files.

## The successful recovery

AES-128 key expansion is bijective. A 16-byte expanded round key is enough to reconstruct the previous or next four 32-bit words, so it is enough to reconstruct the complete 176-byte schedule and the original 16-byte master key. `recover_schedule.py` implements this algebra in both directions:

1. Split the supplied round key into four 32-bit words.
2. Walk backward with the inverse of the AES word recurrence, applying `RotWord`, `SubWord`, and the round constant when reversing a word at position `4r`.
3. Walk forward to regenerate every later round.
4. Compare all 11 recovered round keys with the labeled `k0`–`k10` fields.
5. Encrypt 16 labeled plaintexts with the recovered master key and compare the ciphertexts.

Running `python3 breakthroughs/recover_schedule.py` writes `recovered_training_schedules.json`. For both `t00` and `t01`, every source round `k0` through `k10` reconstructs the exact labeled master key, all 11 labeled round keys match, and all 16 checked AES pairs match.

The recovered master keys are:

| Dataset | Master key `k` | AES pair check |
| --- | --- | ---: |
| `t00` | `8d934ff407d6651972ff6bb3ad781a32` | 16/16 |
| `t01` | `2058e696f89b29a05e08e3cf7880bbee` | 16/16 |

This is a confirmed full-key and full-round-key recovery from a supplied round key. It is not a claim that timing alone recovered the round key: the training files explicitly include `k0`–`k10`.

## Timing breakthrough: expanded final round

The attached paper describes why the final round is a better target than the first round. Its last round uses `T4 = S-box` and no MixColumns. For ciphertext byte `C_i` and candidate final-round byte `q_i`, the looked-up S-box index is `S^-1(C_i XOR q_i)`. Two lookups collide in a 32-byte cache line when their indices have the same upper five bits:

```text
line(S^-1(C_i XOR q_i)) == line(S^-1(C_j XOR q_j))
```

For each byte pair `(i,j)` and candidate pair `(q_i,q_j)`, the implementation computes the conditional mean cycle count for traces satisfying that equality. The correct pair should have a lower mean. It then sums pair costs and applies coordinate-descent local search over a 16-byte `k10` candidate. The script is `expanded_final_round.py`.

The script supports the paper's two-outlier rule with `--max-factor 2`, which keeps timing values no larger than twice the dataset minimum. The full 120-pair graph is available with:

```sh
/Users/alexlealrogers/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  breakthroughs/expanded_final_round.py --pairs 120 --max-factor 2
```

The full graph is a genuine improvement over the earlier single-byte baseline because it uses all 120 byte-pair constraints and targets exact final-round cache-line collisions. It still did not recover the full `k10` on these traces. With the filter, the local-search candidates were not equal to the labeled `k10`; the true global objective was lower than the local candidate objective. This means the timing signal is present but the available observation noise and optimizer are insufficient for a verified timing-only key.

The pairwise rank table is `expanded_final_pair_ranks.csv`, and per-dataset optimizer summaries are `t00_expanded_final_round.json` and `t01_expanded_final_round.json`. These files are overwritten by the latest run, so rerun the command above for reproducibility.

## Why the earlier baseline cannot recover all key bits

The first-round table has four-byte entries and 32-byte cache lines, so eight consecutive table indices share one line. A first-round line score therefore ties eight key guesses and cannot identify the low three key bits. Pairwise first-round collisions recover relationships between bytes but leave a global byte per table family and the low bits unresolved. The final-round attack removes the first-round limitation by using ciphertext and exact pairwise constraints, but still needs global optimization and enough clean cache-eviction signal.

The datasets contain one encryption timing per random plaintext, but the paper's strongest setting assumes the table is evicted before each encryption. The supplied FAQ confirms that `t` measures only `rijndaelEncrypt` with prepared round keys; it does not document a per-trace cache flush. If the tables stay warm across consecutive encryptions, the collision model loses much of its contrast. This is the main experimental limitation visible in the current results.

## Complete inventory

The parent [`experiments/README.md`](../experiments/README.md) indexes difference of means, cross-key templates, timing histograms, DPA-style models, pairwise collisions, neural models, cache-offset tests, final-round models, and key-schedule inversion. Failed timing methods remain preserved with their scripts and training ranks.
