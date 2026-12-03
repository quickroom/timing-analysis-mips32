"""Cross-key cache-line template method for original AES key bytes.

Run: python3 score_improved.py
Writes validation/comparison.csv and improved_scores.csv for the blind set.
The original score_baseline.py and baseline_scores.csv remain separate.
"""

import csv
from pathlib import Path

from load_data import load_dataset

SLOW_THRESHOLD = 10_000
ROOT = Path(__file__).resolve().parent


def aggregate(path: Path) -> tuple[bytes, list[list[int]], list[list[int]]]:
    """For each byte position/value, count traces and slow traces."""
    data = load_dataset(path)
    key = bytes.fromhex(data["k"])
    counts = [[0] * 256 for _ in range(16)]
    slow = [[0] * 256 for _ in range(16)]
    for trace in data["traces"]:
        is_slow = int(trace["t"] > SLOW_THRESHOLD)
        for position, value in enumerate(bytes.fromhex(trace["pt"])):
            counts[position][value] += 1
            slow[position][value] += is_slow
    return key, counts, slow


def line_profile(stats: tuple[bytes, list[list[int]], list[list[int]]],
                 position: int, guess: int) -> list[float]:
    """P(slow | predicted line) for the 32 first-round table lines."""
    _, counts, slow = stats
    rates = []
    for line in range(32):
        byte_values = [guess ^ ((line << 3) | offset) for offset in range(8)]
        count = sum(counts[position][value] for value in byte_values)
        slow_count = sum(slow[position][value] for value in byte_values)
        rates.append(slow_count / count)
    mean = sum(rates) / 32
    return [rate - mean for rate in rates]


def make_template(stats: tuple[bytes, list[list[int]], list[list[int]]]) -> list[list[float]]:
    key = stats[0]
    return [line_profile(stats, position, key[position]) for position in range(16)]


def score(stats: tuple[bytes, list[list[int]], list[list[int]]],
          template: list[list[float]]) -> list[list[float]]:
    """Correlate each candidate's line profile with the training profile."""
    table = []
    for position in range(16):
        row = []
        for guess in range(256):
            candidate = line_profile(stats, position, guess)
            row.append(sum(a * b for a, b in zip(template[position], candidate)))
        table.append(row)
    return table


def ranks(table: list[list[float]], key: bytes) -> list[int]:
    return [1 + sum(value > row[actual] + 1e-12 for value in row)
            for row, actual in zip(table, key)]


def main() -> None:
    t00 = aggregate(ROOT / "t00.tar.gz")
    t01 = aggregate(ROOT / "t01.tar.gz")
    template00 = make_template(t00)
    template01 = make_template(t01)

    # Leave-one-key-out validation: each key is scored using only the other
    # training key's template, so its own labels do not enter its template.
    ranks00 = ranks(score(t00, template01), t00[0])
    ranks01 = ranks(score(t01, template00), t01[0])
    output_dir = ROOT / "validation"
    output_dir.mkdir(exist_ok=True)
    comparison_path = output_dir / "comparison.csv"
    with comparison_path.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["dataset", "byte_position", "improved_rank_256"])
        for name, result in (("t00", ranks00), ("t01", ranks01)):
            for position, rank in enumerate(result):
                writer.writerow([name, position, rank])

    # Both labeled datasets contribute equally to the blind template.
    combined = [[(a + b) / 2 for a, b in zip(template00[position], template01[position])]
                for position in range(16)]
    blind = aggregate(ROOT / "t11_blind.tar.gz")
    blind_scores = score(blind, combined)
    scores_path = ROOT / "improved_scores.csv"
    with scores_path.open("w", newline="") as output:
        writer = csv.writer(output)
        for row in blind_scores:
            writer.writerow(f"{value:.12f}" for value in row)

    for name, result in (("t00", ranks00), ("t01", ranks01)):
        print(f"{name}: mean rank {sum(result)/16:.2f} / 256; ranks {result}")
    print(f"Wrote {comparison_path} and {scores_path} (16 x 256)")


if __name__ == "__main__":
    main()
