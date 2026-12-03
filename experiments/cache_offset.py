"""Test all 4-byte table offsets within a 32-byte cache line.

Run: python3 experiments/cache_offset.py
Uses the slow-trace feature and a four-position pooled first-round template.
"""

import csv
from pathlib import Path

from common import ROOT
from score_improved import aggregate


def profile(stats, position: int, guess: int, offset: int) -> list[float]:
    _, counts, slow = stats
    line_count = 32 if offset == 0 else 33
    rates = []
    for line in range(line_count):
        values = [guess ^ index for index in range(256)
                  if (index + offset) // 8 == line]
        count = sum(counts[position][value] for value in values)
        rates.append(sum(slow[position][value] for value in values) / count)
    average = sum(rates) / line_count
    return [rate - average for rate in rates]


def ranks(train, test, offset: int) -> list[int]:
    training_key = train[0]
    test_key = test[0]
    result = []
    for position in range(16):
        components = [profile(train, other, training_key[other], offset)
                      for other in range(position % 4, 16, 4)]
        template = [sum(component[line] for component in components) / 4
                    for line in range(len(components[0]))]
        scores = []
        for guess in range(256):
            candidate = profile(test, position, guess, offset)
            scores.append(sum(a * b for a, b in zip(template, candidate)))
        result.append(1 + sum(value > scores[test_key[position]] + 1e-12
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
    output = Path(__file__).with_name("cache_offset_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "offset_entries", "mean_rank_256",
                         *[f"byte_{position:02d}" for position in range(16)]])
        writer.writerows(rows)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
