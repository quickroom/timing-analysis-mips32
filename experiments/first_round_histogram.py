"""Compare first-round timing-histogram templates, including the selected one.

Run: python3 experiments/first_round_histogram.py
"""

import csv
from pathlib import Path

from common import ROOT
from score_histogram import BIN_COUNT, aggregate, profile


def ranks(train, test, weighted: bool, pooled: bool) -> list[int]:
    training_key, _ = train
    test_key, _ = test
    result = []
    for position in range(16):
        if pooled:
            components = [profile(train, other, training_key[other])[0]
                          for other in range(position % 4, 16, 4)]
            template = [[sum(components[q][line][bucket] for q in range(4)) / 4
                         for bucket in range(BIN_COUNT)] for line in range(32)]
        else:
            template = profile(train, position, training_key[position])[0]
        average = profile(train, position, training_key[position])[1]
        weights = [1 / max(probability, 0.005) if weighted else 1
                   for probability in average]
        scores = []
        for guess in range(0, 256, 8):
            candidate = profile(test, position, guess)[0]
            scores.append(sum(template[line][bucket] * candidate[line][bucket] * weights[bucket]
                              for line in range(32) for bucket in range(BIN_COUNT)))
        actual_group = test_key[position] >> 3
        group_rank = 1 + sum(value > scores[actual_group] + 1e-15 for value in scores)
        result.append(1 + 8 * (group_rank - 1))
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
                      f"mean rank={sum(byte_ranks)/16:.2f}")
    output = Path(__file__).with_name("first_round_histogram_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "weighted", "pooled", "mean_rank_256",
                         *[f"byte_{position:02d}" for position in range(16)]])
        writer.writerows(rows)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
