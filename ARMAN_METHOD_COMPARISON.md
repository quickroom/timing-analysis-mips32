# Comparison with the analysis arman implementation

## Scope and conclusion

This report compares the existing project methods with the read-only contents
of `/Users/alexlealrogers/programing/timing-analysis-mips32/analysis-arman`.
Nothing inside that directory was changed.

The important conclusion is that Arman's expanded final-round implementation
is a valid, independently reproduced route to the same key. It is not the
exact algorithm used by the original project attack, but it uses the same
underlying Bonneau–Mironov cache-line leakage model. Both implementations
recover the same blind key:

```text
K10 = 30bfd5db843251e52c3d452e7522a7c2
K0  = ff418fff04b26dda29b32b5849a6f1b9
```

Our exhaustive AES check matches `1,048,576 / 1,048,576` blind
plaintext/ciphertext pairs.

## What each project implements

| Area | This project | analysis arman |
| --- | --- | --- |
| Reference attack | First-round K0 difference-of-means/cache-line scoring | Simple final-round same-index bucket attack |
| DPA/CTA | S-box HW, input HW, and bit timing models | Not included as a primary result |
| Profiled method | Cross-key cache-line template attack | Not included as a primary result |
| Neural method | NumPy cache-line MLP diagnostic | Not included |
| Successful final-round method | All 120 byte-pair factors, threshold weighting (`tau=16`), min-sum BP | 15 factors `(0,j)`, z-scored pair tables, best-partner search over `K10[0]` |
| Trace filter | `t <= 2 * min(t)` for the reported attack | `t < 10,000` cycles |
| Schedule inversion | Local AES-128 inversion implementation | `aeskeyschedule.reverse_key_schedule` |
| Blind verification | Exhaustive AES verification of all traces | AES check on a known pair in the attack; report states the same result |
| Rankings | Full 16 × 256 CSVs for retained blind methods | Full simple and expanded K0 ranking CSVs |

## Algorithmic comparison

### Arman's simple final-round attack

For each pair `(0,j)`, it groups traces by
`d = ciphertext[0] XOR ciphertext[j]`. The lowest-average bucket estimates
`K10[0] XOR K10[j]`. It then tries the 256 possible values of `K10[0]`,
reverses the AES schedule, and checks each candidate against one known
plaintext/ciphertext pair.

This is a clean implementation of the same-index collision attack. It is
cheaper than the expanded method but observes only one exact index collision.
It does not directly distinguish the eight entries sharing a cache line.

### Arman's expanded final-round attack

For each `(0,j)`, it constructs a 256 × 256 table. A candidate pair predicts a
collision when:

```text
S_inverse(ciphertext[0] XOR g0) >> 3
  == S_inverse(ciphertext[j] XOR gj) >> 3
```

It z-scores each table, scores each `g0` by the sum of its best partner costs,
sets each other byte to its best partner, and tests candidate full keys in
that order.

Our successful attack uses the same collision equation, but differs in three
ways:

1. It uses all 120 byte pairs rather than only the 15 pairs `(0,j)`.
2. It keeps the lowest 16 pair candidates with threshold weights instead of
   using the raw z-scored means directly.
3. It solves the global 16-byte problem with min-sum belief propagation rather
   than selecting each partner independently from the `(0,j)` tables.

Arman's method is simpler and faster. Our method uses more constraints and is
more explicitly global. The fact that both recover the same key is strong
independent evidence that the leakage model, not an accidental byte-ranking
artifact, is responsible for the result.

### Arman's linear regression method

`linear-regression.py` fits 15 blocks of 256 one-hot features for the values
`ciphertext[0] XOR ciphertext[j]`. This is a useful alternative formulation
of the simple attack and includes an R² model check. However, the `analysis-
arman` results directory does not contain a saved regression result, and the
script requires the unavailable `aeskeyschedule` package in the current
runtime. Therefore it should be described as an implemented exploratory
method, not as a separately verified successful method.

## Direct reproduction of Arman's expanded method

To avoid modifying Arman's directory, the algorithm was reproduced in a
temporary read-only run using the same archives, the same `t < 10,000` filter,
the same 15 `(0,j)` pair tables, z-score normalization, best-partner search,
AES-128 schedule inversion, and plaintext/ciphertext check.

| Dataset | Recovered K10 | Recovered K0 | Candidate rank |
| --- | --- | --- | ---: |
| `t00` | `1cd774a6ac3da23c63757c9515ea8f73` | `8d934ff407d6651972ff6bb3ad781a32` | 1 |
| `t01` | `18e9e9a61cd3352f279ce348497c870c` | `2058e696f89b29a05e08e3cf7880bbee` | 1 |
| `t11_blind` | `30bfd5db843251e52c3d452e7522a7c2` | `ff418fff04b26dda29b32b5849a6f1b9` | 1 |

The blind result is independently confirmed by the exhaustive AES verifier in
this project. Thus Arman's expanded method works, not merely because the CSV
rankings say so, but because the resulting master key encrypts every blind
plaintext to its supplied ciphertext.

## Results and trace efficiency

Arman's `results/RANKINGS.md` reports that, after the `t < 10,000` filter:

- the expanded attack reaches mean K0 rank 1.0 at approximately 32,768 raw
  traces on all three datasets;
- the simple attack generally needs approximately 262,144–524,288 raw traces;
- at the full 1,048,576-trace size, both attacks rank all 16 K0 bytes first.

These trace-count results are valuable additions to the project because our
original validation focused mainly on full-dataset correctness and method
comparison. They provide a clearer efficiency comparison between the simple
and expanded final-round attacks.

The reported gain is theoretically sensible: a 32-byte line contains eight
four-byte table entries, so same-line collisions occur more frequently than
same-index collisions. The expanded attack therefore gets a larger timing
signal, at the cost of a larger pairwise search.

## Ranking caveats

Arman's ranking implementation is useful, but its interpretation should be
stated precisely:

1. It enumerates 8,192 low-cost K10 candidates.
2. It reverses each candidate to K0.
3. It checks each candidate with a known plaintext/ciphertext pair and moves a
   passing candidate to the front.
4. It ranks K0 byte values by their first appearance in that candidate list.

Therefore rank 1 is a verified candidate when AES checking succeeds, but the
ranking is not purely timing-only after the AES check. This is acceptable as a
verification step when plaintext/ciphertext pairs are supplied, but the report
should not imply that the AES check itself supplied the timing ranking.

The `rankings.py` script also contains a hard-coded `BLIND_K0` constant. That
constant is used for evaluation and trace-count summaries, not to construct
the attack candidate, but it should be disclosed because it would be label
leakage if presented as a blind-only evaluation.

## Report comparison

### Strongest parts of Arman's report

- Clear derivation of same-index and same-cache-line final-round leakage.
- A compact, technically meaningful simple-versus-expanded comparison.
- Quantitative trace-efficiency results (`2^15` versus roughly `2^19`).
- A useful explanation of why K0 rankings are all-or-nothing after schedule
  inversion.
- Practical discussion of the slow timing group, timing drift, cache warmth,
  and cache-line alignment assumptions.
- Complete 16 × 256 blind ranking tables for both attacks.

### Strongest parts of this project's report

- Exact source/cache audit in `METHOD_AUDIT.md`.
- Explicit comparison of DPA/CTA, templates, MLP, independent-byte, sparse,
  local-search, and global pairwise methods.
- A fully documented all-120-pair min-sum attack.
- Separate blind outputs for every retained method in `blind_methods/`.
- Exhaustive AES verification over all blind pairs.
- Clear distinction between diagnostic byte rankings and a verified full key.

### Items to correct before submitting Arman's report

- Replace `Arman Chhetri [add the other group members’ full names]` with every
  group member's full name.
- State explicitly that AES plaintext/ciphertext checking is used to verify or
  select candidates.
- Clarify that the `BLIND_K0` constant in `rankings.py` is evaluation-only.
- Distinguish the simple/expanded implementation in `analysis-arman` from the
  all-120-pair min-sum implementation in this project.
- Keep the report's claim that both methods recover the key only when the
  supplied AES pair verification and the full blind dataset match are cited.

## Recommendation

Use Arman's simple-versus-expanded explanation and trace-count figures in the
presentation/report, because they make the attack comparison much stronger.
Use this project's all-120-pair min-sum method as the primary implementation
description if the goal is to explain the exact attack previously used in this
repository. Present Arman's expanded method as an independently reproduced
successful implementation of the same final-round cache-line idea, not as the
literal code path that generated the original project artifacts.
