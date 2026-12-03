"""Rank the true AES key bytes as the baseline sees more traces.

Run separately, for example:
  python3 validate_baseline.py t00.tar.gz
  python3 validate_baseline.py t01.tar.gz
"""

import argparse
import csv
import html
from pathlib import Path

from load_data import load_dataset
from score_baseline import score_table

CHECKPOINTS = [2**power for power in range(14, 21)]


def ranks_at_checkpoint(counts: list[list[int]], sums: list[list[int]], key: bytes) -> list[int]:
    scores = score_table(counts, sums)
    return [1 + sum(value > row[actual] + 1e-9 for value in row)
            for row, actual in zip(scores, key)]


def rank_color(rank: int) -> str:
    # Light green for rank 1, light red for rank 249.
    fraction = (rank - 1) / 248
    red = round(219 + 31 * fraction)
    green = round(244 - 101 * fraction)
    blue = round(219 - 75 * fraction)
    return f"#{red:02x}{green:02x}{blue:02x}"


def write_plot(path: Path, name: str, results: list[tuple[int, list[int]]]) -> None:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="440" viewBox="0 0 1200 440">',
        '<rect width="1200" height="440" fill="white"/>',
        f'<text x="90" y="36" font-size="22" font-family="sans-serif" font-weight="bold">{html.escape(name)}: true-key rank by trace count</text>',
        '<text x="90" y="58" font-size="13" font-family="sans-serif" fill="#555">Rank among 256 guesses; eight guesses tie per cache-line group. Lower is better.</text>',
        '<text x="15" y="105" font-size="13" font-family="sans-serif">Traces</text>',
    ]
    for position in range(16):
        x = 125 + position * 60
        parts.append(f'<text x="{x + 25}" y="105" text-anchor="middle" font-size="13" font-family="sans-serif">{position}</text>')
    parts.append('<text x="1120" y="105" text-anchor="middle" font-size="13" font-family="sans-serif">Mean</text>')
    for row_number, (n, ranks) in enumerate(results):
        y = 115 + row_number * 43
        mean_rank = sum(ranks) / 16
        parts.append(f'<text x="105" y="{y + 25}" text-anchor="end" font-size="13" font-family="sans-serif">{n:,}</text>')
        for position, rank in enumerate(ranks):
            x = 125 + position * 60
            parts.append(f'<rect x="{x}" y="{y}" width="50" height="34" rx="3" fill="{rank_color(rank)}"/>')
            parts.append(f'<text x="{x + 25}" y="{y + 23}" text-anchor="middle" font-size="13" font-family="sans-serif">{rank}</text>')
        parts.append(f'<text x="1120" y="{y + 23}" text-anchor="middle" font-size="14" font-family="sans-serif" font-weight="bold">{mean_rank:.2f}</text>')
    parts.append('<text x="125" y="428" font-size="12" font-family="sans-serif" fill="#555">Green = better rank; red = worse rank. Chance mean with eight-way ties is 125.</text>')
    parts.append('</svg>')
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).with_name("validation"))
    args = parser.parse_args()
    name = args.dataset.name.removesuffix(".tar.gz").removesuffix(".json")
    data = load_dataset(args.dataset)
    key = bytes.fromhex(data["k"])
    if len(key) != 16:
        raise ValueError("Expected a 16-byte training key")
    if len(data["traces"]) < CHECKPOINTS[-1]:
        raise ValueError("Dataset has fewer traces than the final checkpoint")

    counts = [[0] * 256 for _ in range(16)]
    sums = [[0] * 256 for _ in range(16)]
    results = []
    checkpoints = set(CHECKPOINTS)
    for n, trace in enumerate(data["traces"], start=1):
        timing = trace["t"]
        for position, value in enumerate(bytes.fromhex(trace["pt"])):
            counts[position][value] += 1
            sums[position][value] += timing
        if n in checkpoints:
            results.append((n, ranks_at_checkpoint(counts, sums, key)))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.output_dir / f"{name}_ranks.csv"
    with csv_path.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["traces", "byte_position", "rank_256", "rank_32"])
        for n, ranks in results:
            for position, rank in enumerate(ranks):
                writer.writerow([n, position, rank, 1 + (rank - 1) // 8])

    svg_path = args.output_dir / f"{name}_ranks.svg"
    write_plot(svg_path, name, results)
    for n, ranks in results:
        print(f"{name} {n:>7,} traces: mean rank {sum(ranks)/16:.2f} / 256")
    print(f"Full-data ranks: {results[-1][1]}")
    print(f"Wrote {csv_path} and {svg_path}")


if __name__ == "__main__":
    main()
