"""Weighted multi-bin cache-line profile for original AES key bytes.

Run: python3 score_histogram.py
Writes validation/histogram_comparison.csv, histogram_scores.csv, and
histogram_top_candidate.json. This is an exploratory extension of the
unchanged difference-of-means baseline.
"""

import csv
import json
from bisect import bisect_right
from pathlib import Path

from load_data import load_dataset

ROOT = Path(__file__).resolve().parent
EDGES = [6900, 7100, 7300, 7500, 7700, 7900, 8100, 10000,
         12000, 14000, 16000, 17000, 18000, 20000, 30000]
BIN_COUNT = len(EDGES) + 1


def aggregate(path: Path) -> tuple[bytes, list[list[list[int]]]]:
    data = load_dataset(path)
    histogram = [[[0] * BIN_COUNT for _ in range(256)] for _ in range(16)]
    for trace in data["traces"]:
        bucket = bisect_right(EDGES, trace["t"])
        for position, value in enumerate(bytes.fromhex(trace["pt"])):
            histogram[position][value][bucket] += 1
    return bytes.fromhex(data["k"]), histogram


def profile(stats: tuple[bytes, list[list[list[int]]]], position: int, guess: int
            ) -> tuple[list[list[float]], list[float]]:
    histogram = stats[1]
    rates = []
    for line in range(32):
        counts = [sum(histogram[position][guess ^ ((line << 3) | offset)][bucket]
                      for offset in range(8)) for bucket in range(BIN_COUNT)]
        total = sum(counts)
        rates.append([count / total for count in counts])
    average = [sum(rates[line][bucket] for line in range(32)) / 32
               for bucket in range(BIN_COUNT)]
    centered = [[rates[line][bucket] - average[bucket] for bucket in range(BIN_COUNT)]
                for line in range(32)]
    return centered, average


def pooled_template(stats: tuple[bytes, list[list[list[int]]]], position: int
                    ) -> list[list[float]]:
    key = stats[0]
    component_profiles = [profile(stats, other, key[other])[0]
                          for other in range(position % 4, 16, 4)]
    return [[sum(component_profiles[q][line][bucket] for q in range(4)) / 4
             for bucket in range(BIN_COUNT)] for line in range(32)]


def score_one(stats: tuple[bytes, list[list[list[int]]]], position: int,
              template: list[list[float]], weights: list[float]) -> list[float]:
    # The cache-line index ignores the low three key bits, so calculate 32
    # groups and copy each score to its eight tied byte guesses.
    group_scores = []
    for guess in range(0, 256, 8):
        candidate = profile(stats, position, guess)[0]
        group_scores.append(sum(template[line][bucket] * candidate[line][bucket] * weights[bucket]
                                for line in range(32) for bucket in range(BIN_COUNT)))
    return [group_scores[guess >> 3] for guess in range(256)]


def score_cross(train: tuple[bytes, list[list[list[int]]]],
                test: tuple[bytes, list[list[list[int]]]]) -> list[list[float]]:
    rows = []
    for position in range(16):
        template = pooled_template(train, position)
        average = profile(train, position, train[0][position])[1]
        weights = [1 / max(probability, 0.005) for probability in average]
        rows.append(score_one(test, position, template, weights))
    return rows


def ranks(scores: list[list[float]], key: bytes) -> list[int]:
    return [1 + sum(value > row[actual] + 1e-15 for value in row)
            for row, actual in zip(scores, key)]


def main() -> None:
    t00 = aggregate(ROOT / "t00.tar.gz")
    t01 = aggregate(ROOT / "t01.tar.gz")
    ranks00 = ranks(score_cross(t01, t00), t00[0])
    ranks01 = ranks(score_cross(t00, t01), t01[0])
    validation = ROOT / "validation"
    validation.mkdir(exist_ok=True)
    with (validation / "histogram_comparison.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["dataset", "byte_position", "histogram_rank_256"])
        for name, result in (("t00", ranks00), ("t01", ranks01)):
            for position, rank in enumerate(result):
                writer.writerow([name, position, rank])

    blind = aggregate(ROOT / "t11_blind.tar.gz")
    scores = []
    for position in range(16):
        a = pooled_template(t00, position)
        b = pooled_template(t01, position)
        template = [[(a[line][bucket] + b[line][bucket]) / 2 for bucket in range(BIN_COUNT)]
                    for line in range(32)]
        avg_a = profile(t00, position, t00[0][position])[1]
        avg_b = profile(t01, position, t01[0][position])[1]
        weights = [1 / max((avg_a[bucket] + avg_b[bucket]) / 2, 0.005)
                   for bucket in range(BIN_COUNT)]
        scores.append(score_one(blind, position, template, weights))
    with (ROOT / "histogram_scores.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        for row in scores:
            writer.writerow(f"{value:.12f}" for value in row)

    top_groups = [[f"{guess:02x}" for guess, value in enumerate(row) if value == max(row)]
                  for row in scores]
    candidate = "".join(group[0] for group in top_groups)
    result = {
        "dataset": "t11_blind", "method": "weighted pooled timing histogram",
        "key_type": "original AES-128 key", "candidate_hex": candidate,
        "top_guesses_by_byte": top_groups,
        "tie_break": "lowest numeric guess per byte",
        "timing_bin_edges": EDGES,
    }
    (ROOT / "histogram_top_candidate.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"t00 mean rank {sum(ranks00)/16:.2f}; t01 mean rank {sum(ranks01)/16:.2f}")
    print(f"Blind top candidate: {candidate}; top group sizes {[len(group) for group in top_groups]}")


if __name__ == "__main__":
    main()
