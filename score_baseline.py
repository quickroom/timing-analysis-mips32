"""First-round AES timing baseline: 16 original-key bytes x 256 guesses.

Run: python3 score_baseline.py
The output CSV has 16 rows (key byte positions 0..15) and 256 columns
(candidate byte values 0..255, in hexadecimal order).
"""

import argparse
import csv
from pathlib import Path

from load_data import load_dataset


def aggregate(path: Path) -> tuple[list[list[int]], list[list[int]], str]:
    """Count plaintext byte values and sum their corresponding timings."""
    data = load_dataset(path)
    counts = [[0] * 256 for _ in range(16)]
    sums = [[0] * 256 for _ in range(16)]
    for trace in data["traces"]:
        timing = trace["t"]
        for position, value in enumerate(bytes.fromhex(trace["pt"])):
            counts[position][value] += 1
            sums[position][value] += timing
    return counts, sums, data["k"]


def score_table(counts: list[list[int]], sums: list[list[int]]) -> list[list[float]]:
    """Absolute difference of means: predicted first Te line 0 vs all others.

    With aligned 32-byte lines and four-byte entries, line 0 has indices
    0..7. For a candidate key byte g, its eight plaintext byte values are
    g XOR 0 through g XOR 7. Scores retain the source's unspecified t unit.
    """
    scores = []
    for position in range(16):
        total_count = sum(counts[position])
        total_sum = sum(sums[position])
        row = []
        for guess in range(256):
            selected = [guess ^ index for index in range(8)]
            hit_count = sum(counts[position][value] for value in selected)
            hit_sum = sum(sums[position][value] for value in selected)
            other_count = total_count - hit_count
            other_sum = total_sum - hit_sum
            row.append(abs(hit_sum / hit_count - other_sum / other_count))
        scores.append(row)
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path(__file__).with_name("t11_blind.tar.gz"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("baseline_scores.csv"))
    parser.add_argument("--validate", nargs="*", type=Path, default=[])
    args = parser.parse_args()

    counts, sums, _ = aggregate(args.target)
    scores = score_table(counts, sums)
    # Write one row per key-byte position and one column per candidate guess.
    with args.output.open("w", newline="") as output:
        writer = csv.writer(output)
        for row in scores:
            writer.writerow(f"{score:.6f}" for score in row)
    print(f"Wrote {len(scores)} x {len(scores[0])} scores to {args.output}")

    for path in args.validate:
        counts, sums, key_hex = aggregate(path)
        scores = score_table(counts, sums)
        key = bytes.fromhex(key_hex)
        ranks = [1 + sum(value > row[actual] + 1e-9 for value in row) // 8
                 for row, actual in zip(scores, key)]
        print(f"{path.name}: true key's line-group ranks (1=best of 32): {ranks}")


if __name__ == "__main__":
    main()
