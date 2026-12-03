"""Diagnostic: rank one key byte while holding the other 15 at known values.

Run: python3 experiments/oracle_collision.py
This is *not* independent key recovery; it uses the training labels for the
other bytes. It tests whether a first-round line-reuse signal exists at all.
"""

import csv
from pathlib import Path

from common import ROOT, load_dataset

GROUPS = [[position for position in range(16) if position % 4 == remainder]
          for remainder in range(4)]


def main() -> None:
    rows = []
    for name in ("t00", "t01"):
        data = load_dataset(ROOT / f"{name}.tar.gz")
        key = bytes.fromhex(data["k"])
        counts = [[0] * 32 for _ in range(16)]
        raw_sums = [[0] * 32 for _ in range(16)]
        slow_sums = [[0] * 32 for _ in range(16)]
        total_raw = total_slow = 0
        for trace in data["traces"]:
            pt = bytes.fromhex(trace["pt"])
            timing = trace["t"]
            slow = int(timing > 10000)
            total_raw += timing
            total_slow += slow
            other_lines = [(pt[position] ^ key[position]) >> 3 for position in range(16)]
            for position in range(16):
                target_pt_line = pt[position] >> 3
                candidate_groups = {target_pt_line ^ other_lines[other]
                                    for other in GROUPS[position % 4] if other != position}
                for group in candidate_groups:
                    counts[position][group] += 1
                    raw_sums[position][group] += timing
                    slow_sums[position][group] += slow
        n = len(data["traces"])
        del data
        for feature, sums, total in (("raw", raw_sums, total_raw),
                                      ("slow10k", slow_sums, total_slow)):
            ranks = {direction: [] for direction in ("low", "high", "absolute")}
            for position in range(16):
                scores = []
                for group in range(32):
                    hit_count = counts[position][group]
                    hit_sum = sums[position][group]
                    scores.append(hit_sum / hit_count - (total - hit_sum) / (n - hit_count))
                actual = key[position] >> 3
                ranks["low"].append(1 + 8 * sum(value < scores[actual] for value in scores))
                ranks["high"].append(1 + 8 * sum(value > scores[actual] for value in scores))
                ranks["absolute"].append(1 + 8 * sum(abs(value) > abs(scores[actual])
                                                      for value in scores))
            for direction, byte_ranks in ranks.items():
                rows.append([name, feature, direction, sum(byte_ranks) / 16, *byte_ranks])
                print(name, feature, direction, f"mean rank {sum(byte_ranks)/16:.2f}", flush=True)
    output = Path(__file__).with_name("oracle_collision_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "feature", "direction", "mean_rank_256",
                         *[f"byte_{position:02d}" for position in range(16)]])
        writer.writerows(rows)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
