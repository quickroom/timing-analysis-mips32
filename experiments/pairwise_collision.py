"""Test first-round same-table cache-line collision predictions.

Run: python3 experiments/pairwise_collision.py
Ranks 32 possible XOR line-group differences for each of 24 byte pairs.
"""

import csv
from pathlib import Path

from common import ROOT, load_dataset

PAIRS = [(i, j) for remainder in range(4)
         for i in range(remainder, 16, 4) for j in range(i + 4, 16, 4)]
FEATURES = ("raw", "slow10k", "clip18k")


def main() -> None:
    results = []
    for name in ("t00", "t01"):
        data = load_dataset(ROOT / f"{name}.tar.gz")
        key = bytes.fromhex(data["k"])
        counts = [[0] * 32 for _ in PAIRS]
        sums = {feature: [[0] * 32 for _ in PAIRS] for feature in FEATURES}
        for trace in data["traces"]:
            plaintext = bytes.fromhex(trace["pt"])
            timing = trace["t"]
            values = (timing, int(timing > 10000), min(timing, 18000))
            for pair_index, (i, j) in enumerate(PAIRS):
                difference = (plaintext[i] ^ plaintext[j]) >> 3
                counts[pair_index][difference] += 1
                for feature, measured in zip(FEATURES, values):
                    sums[feature][pair_index][difference] += measured
        del data
        for feature in FEATURES:
            ranks = {direction: [] for direction in ("low", "high", "absolute")}
            for pair_index, (i, j) in enumerate(PAIRS):
                means = [sums[feature][pair_index][value] / counts[pair_index][value]
                         for value in range(32)]
                actual = (key[i] ^ key[j]) >> 3
                average = sum(means) / 32
                ranks["low"].append(1 + sum(value < means[actual] for value in means))
                ranks["high"].append(1 + sum(value > means[actual] for value in means))
                ranks["absolute"].append(1 + sum(abs(value - average) > abs(means[actual] - average)
                                                  for value in means))
            for direction, pair_ranks in ranks.items():
                results.append([name, feature, direction, sum(pair_ranks) / 24, *pair_ranks])
                print(name, feature, direction, f"mean pair rank {sum(pair_ranks)/24:.2f}", flush=True)
    output = Path(__file__).with_name("pairwise_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "feature", "direction", "mean_pair_rank_32",
                         *[f"pair_{i:02d}_{j:02d}" for i, j in PAIRS]])
        writer.writerows(results)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
