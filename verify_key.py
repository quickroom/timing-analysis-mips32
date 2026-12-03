"""Verify ranked full-key candidates against blind AES-128 plaintext/ciphertext.

Run: python3 verify_key.py
Requires the `openssl` command. Tests the selected improved candidate, a
reproducible sample of other equally top-scoring candidates, and the baseline
candidate. A match on the first pair is confirmed on 16 additional pairs.
"""

import argparse
import csv
import json
import random
import subprocess
from decimal import Decimal
from pathlib import Path

from load_data import load_dataset

ROOT = Path(__file__).resolve().parent
SEED = 0


def encrypt(key_hex: str, plaintext_hex: str) -> str:
    completed = subprocess.run(
        ["openssl", "enc", "-aes-128-ecb", "-e", "-K", key_hex, "-nopad", "-nosalt"],
        input=bytes.fromhex(plaintext_hex), capture_output=True, check=True,
    )
    return completed.stdout.hex()


def baseline_candidate() -> str:
    with (ROOT / "baseline_scores.csv").open(newline="") as source:
        rows = [[Decimal(value) for value in row] for row in csv.reader(source)]
    if len(rows) != 16 or any(len(row) != 256 for row in rows):
        raise ValueError("Expected a 16 x 256 baseline score table")
    return "".join(f"{min(i for i, value in enumerate(row) if value == max(row)):02x}" for row in rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-size", type=int, default=1024,
                        help="Number of equally top-scoring improved candidates to test (default: 1024)")
    args = parser.parse_args()
    if not 1 <= args.sample_size <= 8**16:
        parser.error("--sample-size must be between 1 and 8^16")

    # Confirm that the local AES command matches this dataset's known-key convention.
    training = load_dataset(ROOT / "t00.tar.gz")
    known = training["traces"][0]
    if encrypt(training["k"], known["pt"]) != known["ct"]:
        raise RuntimeError("AES verification failed on the known t00 key")
    del training

    blind = load_dataset(ROOT / "t11_blind.tar.gz")
    pairs = [(trace["pt"], trace["ct"]) for trace in blind["traces"][:17]]
    del blind
    ranked = json.loads((ROOT / "blind_top_candidate.json").read_text())
    groups = ranked["top_guesses_by_byte"]
    if len(groups) != 16 or any(len(group) != 8 for group in groups):
        raise ValueError("Expected eight top guesses for each of 16 bytes")

    selected = ranked["candidate_hex"]
    rng = random.Random(SEED)
    candidates = [selected]
    seen = {selected}
    while len(candidates) < args.sample_size:
        key = "".join(rng.choice(group) for group in groups)
        if key not in seen:
            candidates.append(key)
            seen.add(key)
    baseline = baseline_candidate()
    if baseline not in seen:
        candidates.append(baseline)
        seen.add(baseline)

    tested_path = ROOT / "tested_candidates.csv"
    matches = []
    first_pair_matches = 0
    selected_ciphertext = encrypt(selected, pairs[0][0])
    with tested_path.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["candidate_hex", "source", "first_pair_match", "confirmed_17_pairs"])
        for index, key in enumerate(candidates):
            source = ("improved_selected" if index == 0 else
                      "baseline_selected" if key == baseline else "improved_top_tie_sample")
            first_match = encrypt(key, pairs[0][0]) == pairs[0][1]
            first_pair_matches += int(first_match)
            confirmed = first_match and all(encrypt(key, pt) == ct for pt, ct in pairs[1:])
            writer.writerow([key, source, int(first_match), int(confirmed)])
            if confirmed:
                matches.append(key)

    report = {
        "dataset": "t11_blind",
        "cipher": "AES-128-ECB, one 16-byte block, no padding",
        "known_key_control": "t00 first plaintext/ciphertext pair matched",
        "improved_selected_candidate": selected,
        "baseline_selected_candidate": baseline,
        "improved_top_tie_sample_size": args.sample_size,
        "sample_seed": SEED,
        "sample_rule": "selected candidate first, then unique uniform choices from each byte's eight top guesses",
        "total_unique_candidates_tested": len(candidates),
        "first_pair_plaintext": pairs[0][0],
        "first_pair_expected_ciphertext": pairs[0][1],
        "improved_selected_ciphertext": selected_ciphertext,
        "first_pair_matches": first_pair_matches,
        "confirmed_keys": matches,
        "tested_candidates_file": tested_path.name,
        "best_ranked_guesses_file": "blind_ranked_guesses.csv",
        "unsearched_top_tie_combinations": 8**16 - args.sample_size,
    }
    report_path = ROOT / "KEY_VERIFICATION.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    text_report = [
        "# AES key verification",
        "",
        "The `t11_blind` dataset includes plaintext/ciphertext pairs. `verify_key.py` checks AES-128 encryption with OpenSSL using the first pair, and confirms any first-pair match against 16 more pairs. A known-key `t00` pair is checked first as a control.",
        "",
        f"**Confirmed blind key:** {', '.join(f'`{key}`' for key in matches) if matches else 'None among tested candidates.'}",
        "",
        f"**Best ranked candidate:** `{selected}` (deterministic choice from eight tied guesses per byte).",
        f"For the first blind plaintext `{pairs[0][0]}`, the recorded ciphertext is `{pairs[0][1]}`; this candidate encrypts it to `{selected_ciphertext}`. It is therefore ruled out as the key.",
        "",
        f"**Search scope:** {args.sample_size:,} unique candidates from the equally top-scoring improved groups, including the selected candidate, plus the baseline candidate where distinct. {len(candidates):,} unique full keys were tested; {first_pair_matches} matched the first pair. The sample uses random seed {SEED}. The {8**16:,} tied full-key combinations were not exhaustively searched.",
        "",
        "See `tested_candidates.csv` for every tested key and result, `KEY_VERIFICATION.json` for machine-readable details, and `blind_ranked_guesses.csv` for the retained byte rankings. Reproduce with `python3 verify_key.py` (requires OpenSSL).",
        "",
    ]
    (ROOT / "KEY_VERIFICATION.md").write_text("\n".join(text_report), encoding="utf-8")
    print(f"Known-key AES control passed. Tested {len(candidates):,} blind full-key candidates.")
    print(f"Confirmed keys: {matches if matches else 'none'}")
    print(f"Wrote {tested_path}, {report_path}, and {ROOT / 'KEY_VERIFICATION.md'}")


if __name__ == "__main__":
    main()
