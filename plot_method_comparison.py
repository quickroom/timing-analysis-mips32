"""Plot baseline and improved true-byte ranks for both training keys."""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VALIDATION = ROOT / "validation"


def read_ranks(name: str) -> tuple[list[int], list[int]]:
    with (VALIDATION / f"{name}_ranks.csv").open(newline="") as source:
        baseline = [int(row["rank_256"]) for row in csv.DictReader(source)
                    if int(row["traces"]) == 1_048_576]
    with (VALIDATION / "comparison.csv").open(newline="") as source:
        improved = [int(row["improved_rank_256"]) for row in csv.DictReader(source)
                    if row["dataset"] == name]
    if len(baseline) != 16 or len(improved) != 16:
        raise ValueError(f"Expected 16 full-data ranks for {name}")
    return baseline, improved


def main() -> None:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
        '<rect width="1200" height="720" fill="white"/>',
        '<text x="80" y="36" font-size="23" font-weight="bold" font-family="sans-serif">True-byte ranks: baseline versus improved</text>',
        '<text x="80" y="58" font-size="13" font-family="sans-serif" fill="#555">Full 1,048,576 traces per dataset. Lower rank is better; chance mean is 125.</text>',
        '<rect x="890" y="24" width="16" height="16" fill="#aab2bd"/>',
        '<text x="912" y="37" font-size="13" font-family="sans-serif">Baseline</text>',
        '<rect x="1010" y="24" width="16" height="16" fill="#2878b8"/>',
        '<text x="1032" y="37" font-size="13" font-family="sans-serif">Improved</text>',
    ]
    for panel, name in enumerate(("t00", "t01")):
        baseline, improved = read_ranks(name)
        top = 115 + panel * 300
        bottom = top + 220
        parts.append(f'<text x="80" y="{top - 20}" font-size="18" font-weight="bold" font-family="sans-serif">{name}: mean {sum(baseline)/16:.1f} → {sum(improved)/16:.1f}</text>')
        chance_y = bottom - 125 / 256 * 220
        parts.append(f'<line x1="105" y1="{chance_y:.1f}" x2="1120" y2="{chance_y:.1f}" stroke="#cc8b39" stroke-dasharray="5,5"/>')
        parts.append(f'<text x="98" y="{chance_y + 4:.1f}" text-anchor="end" font-size="12" font-family="sans-serif">125</text>')
        parts.append(f'<line x1="105" y1="{bottom}" x2="1120" y2="{bottom}" stroke="#333"/>')
        for position, (old, new) in enumerate(zip(baseline, improved)):
            x = 125 + position * 62
            for offset, rank, color in ((0, old, "#aab2bd"), (19, new, "#2878b8")):
                height = rank / 256 * 220
                parts.append(f'<rect x="{x + offset}" y="{bottom-height:.2f}" width="16" height="{height:.2f}" fill="{color}"/>')
            parts.append(f'<text x="{x + 17}" y="{bottom + 19}" text-anchor="middle" font-size="12" font-family="sans-serif">{position}</text>')
    parts.append('<text x="565" y="708" text-anchor="middle" font-size="13" font-family="sans-serif">Key byte position</text>')
    parts.append('</svg>')
    output = VALIDATION / "method_comparison.svg"
    output.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
