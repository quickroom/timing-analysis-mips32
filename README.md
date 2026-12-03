# Timing Analysis on MIPS32

University project repository for cache-based timing analysis of the supplied MIPS32 AES implementation.

## Result

The expanded final-round cache attack recovered the t11 blind dataset key:

```text
K10: 30bfd5db843251e52c3d452e7522a7c2
K0:  ff418fff04b26dda29b32b5849a6f1b9
```

The recovered AES-128 master key reproduced **1,048,576 / 1,048,576** supplied ciphertexts. The complete schedule and verification count are in `breakthroughs/t11/t11_candidate_recovery.json`.

## Method

The final attack uses 120 ciphertext-byte-pair factors. For each candidate pair of final-round bytes, it tests whether the inverse S-box indices share a 32-byte `Te4` cache line. Timing means are filtered with `t <= 2 * min(t)`, threshold-weighted at `tau=16`, and combined with min-sum belief propagation. AES-128 key-schedule inversion then converts recovered `K10` to `K0`.

The baseline difference-of-means and other attempted methods remain in the repository for comparison.

## Contents

- `load_data.py`: archive/JSON loader
- `score_baseline.py`, `score_improved.py`, `validate_baseline.py`: baseline and validation
- `experiments/`: DPA, histogram, neural, cache-offset, pairwise, and schedule experiments
- `breakthroughs/t11/`: reproducible blind attack and exhaustive AES verifier
- `validation/`: rank tables and plots
- `submission/`: final report PDF/DOCX and presentation PPTX

## Reproducing the blind result

The raw archives are intentionally not committed. Place `t11_blind.tar.gz` at the project root, then run:

```sh
python3 breakthroughs/t11/expanded_final_round.py t11_blind --pairs 120 \
  --max-factor 2 --cost weight --threshold 16 --optimizer bp
python3 breakthroughs/t11/verify_candidate.py
```

The verifier should report `1048576` matches.

## Data handling

The raw archives and training JSON files are excluded because they are large and contain supplied labels. Keep them locally and do not publish them unless the course staff explicitly permits it.
