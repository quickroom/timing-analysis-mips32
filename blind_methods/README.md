# Blind method comparison

All retained timing methods were run on `t11_blind.tar.gz` without reading
blind key labels. Every ranking CSV contains all 256 candidates for each of
the 16 byte positions.

| Method | Target | Top candidate | Interpretation |
| --- | --- | --- | --- |
| Reference difference of means | K0 | `b07858f8482890b8c8a8c85080b8b000` | Cache-line groups only; unresolved low bits |
| DPA/CTA S-box Hamming weight | K0 | `2834ee367c30c7bbe9a9267e3bd3a560` | Partially informative; not independently verified |
| Cross-key template | K0 | `08287028b89868f86088c070b8402830` | Partially informative; not independently verified |
| NumPy MLP | K0 | `3010f068c8b0a080b0b89078889060b0` | Exploratory ranking; not independently verified |
| Independent final-round score | K10 | `63b3c47ca17cbccd408458bfa9e769c0` | Fails without joint pair constraints |
| Expanded 120-pair min-sum BP | K10 | `30bfd5db843251e52c3d452e7522a7c2` | Full round key recovered |

The expanded candidate was inverted through the AES-128 schedule to
`K0 = ff418fff04b26dda29b32b5849a6f1b9`. AES encryption reproduced all
`1,048,576 / 1,048,576` blind ciphertexts. The complete schedule and
verification are in [`../breakthroughs/t11/t11_candidate_recovery.json`](../breakthroughs/t11/t11_candidate_recovery.json).

## Reproduction

Place the private archive at the repository root and run:

```sh
python3 blind_methods/run_all_blind_methods.py
python3 breakthroughs/expanded_final_round.py t11_blind --pairs 120 \
  --max-factor 2 --cost weight --threshold 16 --optimizer bp
python3 breakthroughs/t11/verify_candidate.py
```

The blind archive is not committed. No blind labels are used to create the
rankings; the AES match count is an independent verification of the joint
candidate.
