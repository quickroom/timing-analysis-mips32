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

The simple first-round reference attack remains in the repository to document the limitation of single-byte cache-line scoring. It is a measurement baseline, not a successful full-key attack. The final repository keeps only methods and artifacts used by the report's argument.

## Contents

- `load_data.py`: archive/JSON loader
- `score_baseline.py`, `validate_baseline.py`: baseline and training validation
- `experiments/expanded_round_sweep.py`: training-only parameter robustness check
- `experiments/dpa_models.py`, `cross_key_template.py`, `neural_line_model.py`: training-only DPA/CTA, profiled-template, and NumPy-MLP experiments
- `METHOD_AUDIT.md`: exact Te-table lookup dependencies and MIPS32 cache geometry
- `breakthroughs/t11/`: reproducible blind attack and exhaustive AES verifier
- `blind_methods/`: blind rankings from every retained partial method plus the verified joint result
- `validation/`: rank tables and plots
- `submission/`: final report PDF/DOCX and final presentation PPTX

## Reproducing the blind result

The raw archives are intentionally not committed. Place `t11_blind.tar.gz` at the project root, then run:

```sh
python3 breakthroughs/t11/expanded_final_round.py t11_blind --pairs 120 \
  --max-factor 2 --cost weight --threshold 16 --optimizer bp
python3 breakthroughs/t11/verify_candidate.py
```

The verifier should report `1048576` matches.

## Training-only method comparison

The reference first-round attack does not recover a complete key because each cache line represents eight table entries. The expanded final-round attack is the only method retained as a full-key timing attack. Its threshold and filtering sweep recovered both labeled K10 values for `t00` and `t01` with `t <= 1.5 * min(t)` and `t <= 2 * min(t)`; `3 * min(t)` failed on both. The reported blind result uses the verified `2 * min(t)`, `tau=16` configuration.

## Data handling

The raw archives and training JSON files are excluded because they are large and contain supplied labels. Keep them locally and do not publish them unless the course staff explicitly permits it.
