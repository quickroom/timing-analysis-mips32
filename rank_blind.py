"""Run the chosen method on t11_blind and save ranked key guesses.

Run: python3 rank_blind.py
Use --reuse-scores to rank an existing improved_scores.csv without rerunning
the three-dataset scoring step.
"""

import argparse
import csv
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_scores(path: Path) -> list[list[Decimal]]:
    with path.open(newline="") as source:
        rows = [[Decimal(value) for value in row] for row in csv.reader(source)]
    if len(rows) != 16 or any(len(row) != 256 for row in rows):
        raise ValueError("Expected a 16 x 256 score table")
    if any(not score.is_finite() for row in rows for score in row):
        raise ValueError("Score table contains a non-finite value")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-scores", action="store_true")
    args = parser.parse_args()

    scores_path = ROOT / "improved_scores.csv"
    if not args.reuse_scores:
        subprocess.run([sys.executable, str(ROOT / "score_improved.py")], check=True)
    scores = load_scores(scores_path)

    ranked_path = ROOT / "blind_ranked_guesses.csv"
    top_groups = []
    selected = []
    with ranked_path.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["byte_position", "rank_256", "guess_hex", "score"])
        for position, row in enumerate(scores):
            ordered = sorted(range(256), key=lambda guess: (-row[guess], guess))
            best = row[ordered[0]]
            top = [guess for guess in ordered if row[guess] == best]
            top_groups.append([f"{guess:02x}" for guess in top])
            selected.append(min(top))
            rank = 1
            for order, guess in enumerate(ordered):
                if order and row[guess] != row[ordered[order - 1]]:
                    rank = order + 1
                writer.writerow([position, rank, f"{guess:02x}", str(row[guess])])

    candidate = bytes(selected).hex()
    tie_count = 1
    for group in top_groups:
        tie_count *= len(group)
    result = {
        "dataset": "t11_blind",
        "method": "slow10k cross-key first-round line template",
        "key_type": "original AES-128 key",
        "candidate_hex": candidate,
        "tie_break": "smallest numeric guess at each byte position",
        "top_guesses_by_byte": top_groups,
        "equally_top_scoring_full_keys": tie_count,
        "ranked_guesses_file": ranked_path.name,
        "score_table_file": scores_path.name,
    }
    result_path = ROOT / "blind_top_candidate.json"
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    guide = [
        "# Blind dataset results",
        "",
        "The chosen first-round method was run on `t11_blind.tar.gz` using templates learned from both labeled datasets. The complete 16 × 256 score table is `improved_scores.csv`; `blind_ranked_guesses.csv` sorts all 256 guesses for each byte by descending score. Ranks use competition ranking, so tied guesses share a rank.",
        "",
        f"**Top full-key candidate (deterministic tie break):** `{candidate}`",
        "",
        "| Byte | Equally top-ranked guesses | Selected byte |",
        "| ---: | --- | --- |",
    ]
    for position, (group, guess) in enumerate(zip(top_groups, selected)):
        guide.append(f"| {position} | {', '.join(f'`{value}`' for value in group)} | `{guess:02x}` |")
    guide.extend([
        "",
        f"Each top group has {len(top_groups[0])} guesses; their combinations yield **{tie_count:,} equally top-scoring full keys** under this separable score. The selected candidate takes the smallest byte in each tied group. The low three bits of every byte remain unresolved by this cache-line model, and the training validation was weak, so this candidate is a ranking output rather than a verified key.",
        "",
        "Reproduce all files with `python3 rank_blind.py`. To regenerate rankings from the existing score table, use `python3 rank_blind.py --reuse-scores`.",
        "",
    ])
    (ROOT / "BLIND_RESULTS.md").write_text("\n".join(guide), encoding="utf-8")
    print(f"Top full-key candidate: {candidate}")
    print(f"Equally top-scoring full keys: {tie_count:,}")
    print(f"Wrote {ranked_path}, {result_path}, and {ROOT / 'BLIND_RESULTS.md'}")


if __name__ == "__main__":
    main()
