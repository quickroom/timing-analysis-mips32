"""Validate slow-trace cross-key templates on the two training keys only."""

import csv
from pathlib import Path

from common import ROOT
from score_improved import aggregate, make_template, ranks, score


def main() -> None:
    t00 = aggregate(ROOT / "t00.tar.gz")
    t01 = aggregate(ROOT / "t01.tar.gz")
    results = {
        "t00": ranks(score(t00, make_template(t01)), t00[0]),
        "t01": ranks(score(t01, make_template(t00)), t01[0]),
    }
    output = Path(__file__).with_name("cross_key_template_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "mean_rank_256", *[f"byte_{i:02d}" for i in range(16)]])
        for name, byte_ranks in results.items():
            writer.writerow([name, sum(byte_ranks) / 16, *byte_ranks])
            print(name, f"mean rank {sum(byte_ranks)/16:.2f}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
