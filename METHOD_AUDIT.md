# Method and implementation audit

This audit follows the recommendations in the project notes and is based on
the supplied `rijndael-alg-fst.c`, `rijndael-alg-fst.h`, and `cpu.md` files.

## Hardware/timing model

The target is a MediaTek MT7621 with a MIPS 1004Kc core. The reported L1 data
cache is 32 KiB, 4-way, 256 sets, with 32-byte cache lines. A 32-bit T-table
entry is therefore eight entries per cache line, so the observable line index
is `table_index >> 3` (five bits). The L2 unified cache is 256 KiB, 8-way,
1024 sets, also with 32-byte lines. The traces contain scalar encryption time,
so the experiments use timing as the leakage channel rather than assuming a
power measurement.

## Exact table lookups

The encryption implementation defines `Te0`–`Te3` and uses them in every full
round. In the first full round the four output words contain the lookup
pattern:

```text
Te0[s0 >> 24]  Te1[s1 >> 16]  Te2[s2 >> 8]  Te3[s3]
Te0[s1 >> 24]  Te1[s2 >> 16]  Te2[s3 >> 8]  Te3[s0]
Te0[s2 >> 24]  Te1[s3 >> 16]  Te2[s0 >> 8]  Te3[s1]
Te0[s3 >> 24]  Te1[s0 >> 16]  Te2[s1 >> 8]  Te3[s2]
```

Before this round, `s0..s3` are the state after AddRoundKey. Consequently,
each first-round byte has the form `plaintext_byte XOR K0_byte`, and its
table-line membership is a direct K0 leakage hypothesis. The full-unrolled
code repeats the same pattern for rounds 2–9 (and conditional rounds for
larger AES variants); unrolling changes instruction layout but does not remove
the data-dependent table addresses. The final round uses `Te4` and the final
round key, so a ciphertext-side hypothesis is
`inverse_sbox(ciphertext_byte XOR K10_byte)` followed by `>> 3`.

## Tested methods

The repository contains reproducible training-only implementations of:

1. First-round difference-of-means/reference scoring.
2. DPA-style timing correlation with S-box Hamming weight, input Hamming
   weight, and S-box bit models, including raw, thresholded, and clipped
   timing features.
3. Cross-key cache-line templates (a profiled/linear timing model).
4. A small cache-line MLP trained with NumPy only, evaluated cross-key.
5. Independent single-byte final-round variance scoring.
6. Expanded final-round pair constraints with 16 or all 120 byte pairs, using
   coordinate descent or min-sum belief propagation.

The exact training outcomes are in `experiments/alternative_method_results.csv`,
`dpa_results.csv`, `cross_key_template_results.csv`, and `neural_results.csv`.
Only the complete 120-pair min-sum method recovers both complete K10 values.

## Why no CNN/autoencoder claim is made

Each archive contains many traces but only one fixed key. That is enough to
train a profiled classifier for a fixed experiment, but not enough to establish
generalization across unknown keys. The bundled Python environment also has no
PyTorch, TensorFlow, or scikit-learn. A deep model would therefore be an
unfairly high-capacity memorizer rather than evidence of a better key attack.
The NumPy MLP is included as the reproducible lightweight neural analogue and
is reported honestly as unsuccessful.
