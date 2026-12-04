"""Test S-box and input-byte DPA-style value models against scalar timing.

Run: python3 experiments/dpa_models.py
Saves experiments/dpa_results.csv, including the failures.
"""

import csv
from pathlib import Path

from common import ROOT, SBOX, load_dataset

FEATURES = ("raw", "slow10k", "clip18k")
MODELS = ("sbox_hw", "input_hw", "sbox_bit0", "sbox_bit7")


def predicted(model: str, value: int) -> int:
    if model == "sbox_hw":
        return SBOX[value].bit_count()
    if model == "input_hw":
        return value.bit_count()
    if model == "sbox_bit0":
        return SBOX[value] & 1
    return SBOX[value] >> 7


def main() -> None:
    results = []
    for name in ("t00", "t01"):
        data = load_dataset(ROOT / f"{name}.tar.gz")
        key = bytes.fromhex(data["k"])
        counts = [[0] * 256 for _ in range(16)]
        sums = {feature: [[0] * 256 for _ in range(16)] for feature in FEATURES}
        for trace in data["traces"]:
            timing = trace["t"]
            values = (timing, int(timing > 10000), min(timing, 18000))
            for position, value in enumerate(bytes.fromhex(trace["pt"])):
                counts[position][value] += 1
                for feature, measured in zip(FEATURES, values):
                    sums[feature][position][value] += measured
        del data
        for feature in FEATURES:
            for model in MODELS:
                ranks = []
                for position in range(16):
                    n = sum(counts[position])
                    average = sum(sums[feature][position]) / n
                    scores = []
                    for guess in range(256):
                        signal = [predicted(model, value ^ guess) for value in range(256)]
                        signal_average = sum(counts[position][value] * signal[value]
                                             for value in range(256)) / n
                        covariance = sum((sums[feature][position][value]
                                          - counts[position][value] * average)
                                         * (signal[value] - signal_average)
                                         for value in range(256))
                        scores.append(abs(covariance))
                    ranks.append(1 + sum(score > scores[key[position]] + 1e-9
                                         for score in scores))
                results.append([name, feature, model, sum(ranks) / 16, *ranks])
                print(name, feature, model, f"mean rank {sum(ranks)/16:.2f}", flush=True)
    output = Path(__file__).with_name("dpa_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "feature", "model", "mean_rank_256",
                         *[f"byte_{i:02d}" for i in range(16)]])
        writer.writerows(results)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
