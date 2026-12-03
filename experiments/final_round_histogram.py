"""Test timing-histogram templates for last-round AES key bytes.

Run: python3 experiments/final_round_histogram.py
These results target k10, not the original key k.
"""

import csv
from bisect import bisect_right
from pathlib import Path

from common import INVERSE_SBOX, ROOT, load_dataset
from score_histogram import BIN_COUNT, EDGES

GROUPS = [[[ciphertext for ciphertext in range(256)
            if (INVERSE_SBOX[ciphertext ^ guess] >> 3) == line]
           for line in range(32)] for guess in range(256)]


def aggregate(path: Path):
    data = load_dataset(path)
    histogram = [[[0] * BIN_COUNT for _ in range(256)] for _ in range(16)]
    for trace in data["traces"]:
        bucket = bisect_right(EDGES, trace["t"])
        for position, value in enumerate(bytes.fromhex(trace["ct"])):
            histogram[position][value][bucket] += 1
    return bytes.fromhex(data["k10"]), histogram


def profile(stats, position: int, guess: int):
    histogram = stats[1]
    rates = []
    for line in range(32):
        counts = [sum(histogram[position][value][bucket] for value in GROUPS[guess][line])
                  for bucket in range(BIN_COUNT)]
        total = sum(counts)
        rates.append([count / total for count in counts])
    average = [sum(rates[line][bucket] for line in range(32)) / 32
               for bucket in range(BIN_COUNT)]
    return [[rates[line][bucket] - average[bucket] for bucket in range(BIN_COUNT)]
            for line in range(32)], average


def ranks(train, test, weighted: bool, pooled: bool) -> list[int]:
    training_key, _ = train
    test_key, _ = test
    result = []
    for position in range(16):
        if pooled:
            components = [profile(train, other, training_key[other])[0]
                          for other in range(16)]
            template = [[sum(components[q][line][bucket] for q in range(16)) / 16
                         for bucket in range(BIN_COUNT)] for line in range(32)]
        else:
            template = profile(train, position, training_key[position])[0]
        average = profile(train, position, training_key[position])[1]
        weights = [1 / max(probability, 0.005) if weighted else 1
                   for probability in average]
        scores = []
        for guess in range(256):
            candidate = profile(test, position, guess)[0]
            scores.append(sum(template[line][bucket] * candidate[line][bucket] * weights[bucket]
                              for line in range(32) for bucket in range(BIN_COUNT)))
        result.append(1 + sum(value > scores[test_key[position]] + 1e-15 for value in scores))
    return result


def main() -> None:
    t00 = aggregate(ROOT / "t00.tar.gz")
    t01 = aggregate(ROOT / "t01.tar.gz")
    rows = []
    for weighted in (False, True):
        for pooled in (False, True):
            for name, train, test in (("t00", t01, t00), ("t01", t00, t01)):
                byte_ranks = ranks(train, test, weighted, pooled)
                rows.append([name, int(weighted), int(pooled), sum(byte_ranks) / 16, *byte_ranks])
                print(name, f"weighted={weighted}", f"pooled={pooled}",
                      f"mean rank={sum(byte_ranks)/16:.2f}", flush=True)
    output = Path(__file__).with_name("final_round_histogram_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "weighted", "pooled", "mean_rank_256",
                         *[f"byte_{position:02d}" for position in range(16)]])
        writer.writerows(rows)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
