# AES key verification

The `t11_blind` dataset includes plaintext/ciphertext pairs. `verify_key.py` checks AES-128 encryption with OpenSSL using the first pair, and confirms any first-pair match against 16 more pairs. A known-key `t00` pair is checked first as a control.

**Confirmed blind key:** None among tested candidates.

**Best ranked candidate:** `08287028b89868f86088c070b8402830` (deterministic choice from eight tied guesses per byte).
For the first blind plaintext `0eea1930f1c4bf5a57b5cf7fbdf93caf`, the recorded ciphertext is `4d8e2bf4211f972e6407f61638e1f153`; this candidate encrypts it to `d4361cc6e9c148638987247ef213cb72`. It is therefore ruled out as the key.

**Search scope:** 1,024 unique candidates from the equally top-scoring improved groups, including the selected candidate, plus the baseline candidate where distinct. 1,025 unique full keys were tested; 0 matched the first pair. The sample uses random seed 0. The 281,474,976,710,656 tied full-key combinations were not exhaustively searched.

See `tested_candidates.csv` for every tested key and result, `KEY_VERIFICATION.json` for machine-readable details, and `blind_ranked_guesses.csv` for the retained byte rankings. Reproduce with `python3 verify_key.py` (requires OpenSSL).
