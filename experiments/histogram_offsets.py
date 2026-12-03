"""Test weighted timing-histogram profiles at all cache-line offsets.

Run: python3 experiments/histogram_offsets.py
Offset is measured in four-byte table entries (0..7) within a 32-byte line.
"""

import csv
from pathlib import Path

from common import ROOT
from score_histogram import BIN_COUNT, aggregate


def rates(stats, position: int, guess: int, offset: int) -> list[list[float]]:
    histogram = stats[1]
    line_count = 32 if offset == 0 else 33
    result = []
    for line in range(line_count):
        first = max(0, 8 * line - offset)
        last = min(256, 8 * (line + 1) - offset)
        counts = [0] * BIN_COUNT
        for index in range(first, last):
            values = histogram[position][guess ^ index]
            for bucket in range(BIN_COUNT):
                counts[bucket] += values[bucket]
        total = sum(counts)
        result.append([count / total for count in counts])
    return result


def centered(table: list[list[float]]) -> tuple[list[list[float]], list[float]]:
    line_count = len(table)
    average = [sum(table[line][bucket] for line in range(line_count)) / line_count
               for bucket in range(BIN_COUNT)]
    return [[table[line][bucket] - average[bucket] for bucket in range(BIN_COUNT)]
            for line in range(line_count)], average


def ranks(train, test, offset: int) -> list[int]:
    training_key = train[0]
    test_key = test[0]
    result = []
    for position in range(16):
        components = [centered(rates(train, other, training_key[other], offset))[0]
                      for other in range(position % 4, 16, 4)]
        line_count = len(components[0])
        template = [[sum(components[q][line][bucket] for q in range(4)) / 4
                     for bucket in range(BIN_COUNT)] for line in range(line_count)]
        average = centered(rates(train, position, training_key[position], offset))[1]
        weights = [1 / max(probability, 0.005) for probability in average]
        scores = []
        for guess in range(256):
            candidate = rates(test, position, guess, offset)
            scores.append(sum(template[line][bucket] * candidate[line][bucket] * weights[bucket]
                              for line in range(line_count) for bucket in range(BIN_COUNT)))
        result.append(1 + sum(value > scores[test_key[position]] + 1e-15
                              for value in scores))
    return result


def main() -> None:
    t00 = aggregate(ROOT / "t00.tar.gz")
    t01 = aggregate(ROOT / "t01.tar.gz")
    rows = []
    for offset in range(8):
        for name, train, test in (("t00", t01, t00), ("t01", t00, t01)):
            byte_ranks = ranks(train, test, offset)
            rows.append([name, offset, sum(byte_ranks) / 16, *byte_ranks])
            print(name, f"offset={offset} entries", f"mean rank={sum(byte_ranks)/16:.2f}", flush=True)
    output = Path(__file__).with_name("histogram_offset_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "offset_entries", "mean_rank_256",
                         *[f"byte_{position:02d}" for position in range(16)]])
        writer.writerows(rows)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
