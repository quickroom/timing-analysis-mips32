"""Historical blind-data check from before the training-only instruction.

Retained for reproducibility; excluded from the current training-only workflow.
It requires OpenSSL and reads t11_blind if explicitly run.
"""

import csv
import json
import random
from pathlib import Path

from common import ROOT, load_dataset
from verify_key import encrypt

SAMPLE_SIZE = 1024
SEED = 1


def main() -> None:
    report = json.loads((ROOT / "histogram_top_candidate.json").read_text())
    groups = report["top_guesses_by_byte"]
    selected = report["candidate_hex"]
    if len(groups) != 16 or any(len(group) != 8 for group in groups):
        raise ValueError("Expected 16 groups with eight tied guesses each")
    data = load_dataset(ROOT / "t11_blind.tar.gz")
    pairs = [(trace["pt"], trace["ct"]) for trace in data["traces"][:17]]
    rng = random.Random(SEED)
    candidates = [selected]
    seen = {selected}
    while len(candidates) < SAMPLE_SIZE:
        key = "".join(rng.choice(group) for group in groups)
        if key not in seen:
            candidates.append(key)
            seen.add(key)

    matches = []
    output = Path(__file__).with_name("histogram_verification.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["candidate_hex", "first_pair_match", "confirmed_17_pairs"])
        for key in candidates:
            first_match = encrypt(key, pairs[0][0]) == pairs[0][1]
            confirmed = first_match and all(encrypt(key, pt) == ct for pt, ct in pairs[1:])
            writer.writerow([key, int(first_match), int(confirmed)])
            if confirmed:
                matches.append(key)
    result = {
        "method": report["method"], "dataset": "t11_blind",
        "sample_size": SAMPLE_SIZE, "sample_seed": SEED,
        "selected_candidate": selected, "confirmed_keys": matches,
        "total_tied_full_keys": 8**16,
        "tested_file": output.name,
    }
    result_path = output.with_suffix(".json")
    result_path.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Tested {SAMPLE_SIZE:,} histogram candidates; confirmed keys: {matches or 'none'}")


if __name__ == "__main__":
    main()
