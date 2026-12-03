# t11 blind-data recovery

`t11_blind.tar.gz` contains 1,048,576 plaintext/ciphertext/timing traces but no usable `k` or `k0`–`k10` labels. The successful attack is the expanded final-round cache-timing model from the supplied paper.

For each ciphertext-byte pair `(i,j)` and candidate last-round bytes `(q_i,q_j)`, the code selects traces for which

```text
line(S^-1(C[i] XOR q_i)) == line(S^-1(C[j] XOR q_j))
```

These candidates predict a shared `Te4` cache line. The pair table is the conditional mean timing. Traces are restricted to `t <= 2 * min(t)`. For each 256×256 pair table, only the lowest `tau=16` entries receive positive threshold weight. Min-sum belief propagation combines all 120 byte-pair factors.

## Recovered key

```text
k10 = 30bfd5db843251e52c3d452e7522a7c2
master key = ff418fff04b26dda29b32b5849a6f1b9
```

AES-128 key-schedule inversion gives all round keys in `t11_candidate_recovery.json`. Encrypting every blind plaintext with the recovered master key matches every supplied ciphertext: **1,048,576 / 1,048,576**.

## Reproduce

```sh
/Users/alexlealrogers/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  breakthroughs/t11/expanded_final_round.py t11_blind --pairs 120 --max-factor 2 \
  --cost weight --threshold 16 --optimizer bp

/Users/alexlealrogers/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  breakthroughs/t11/verify_candidate.py
```

The CSV contains all 120 pair diagnostics; the JSON contains the candidate, recovered master key, complete schedule, and verification count.
