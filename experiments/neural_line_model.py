"""Train a small neural cache-line timing model on one key, test the other.

Run: python3 experiments/neural_line_model.py
Uses only t00 and t01. No external machine-learning package is required.
"""

import csv
import math
import random
from pathlib import Path

from common import ROOT
from score_improved import aggregate

HIDDEN = 8
EPOCHS = 500
LEARNING_RATE = 1.0


def line_totals(stats, position: int, guess: int) -> tuple[list[int], list[int]]:
    _, counts, slow = stats
    n = [sum(counts[position][guess ^ ((line << 3) | offset)] for offset in range(8))
         for line in range(32)]
    s = [sum(slow[position][guess ^ ((line << 3) | offset)] for offset in range(8))
         for line in range(32)]
    return n, s


def fit(training, position: int) -> list[float]:
    counts, slow = line_totals(training, position, training[0][position])
    total = sum(counts)
    rng = random.Random(position)
    w1 = [[rng.uniform(-0.1, 0.1) for _ in range(32)] for _ in range(HIDDEN)]
    b1 = [0.0] * HIDDEN
    w2 = [rng.uniform(-0.1, 0.1) for _ in range(HIDDEN)]
    b2 = 0.0
    for _ in range(EPOCHS):
        gw1 = [[0.0] * 32 for _ in range(HIDDEN)]
        gb1 = [0.0] * HIDDEN
        gw2 = [0.0] * HIDDEN
        gb2 = 0.0
        for line in range(32):
            hidden = [math.tanh(w1[h][line] + b1[h]) for h in range(HIDDEN)]
            logit = b2 + sum(w2[h] * hidden[h] for h in range(HIDDEN))
            probability = 1 / (1 + math.exp(-logit))
            error = (counts[line] * probability - slow[line]) / total
            gb2 += error
            for h in range(HIDDEN):
                gw2[h] += error * hidden[h]
                back = error * w2[h] * (1 - hidden[h] ** 2)
                gw1[h][line] += back
                gb1[h] += back
        b2 -= LEARNING_RATE * gb2
        for h in range(HIDDEN):
            w2[h] -= LEARNING_RATE * gw2[h]
            b1[h] -= LEARNING_RATE * gb1[h]
            for line in range(32):
                w1[h][line] -= LEARNING_RATE * gw1[h][line]
    probabilities = []
    for line in range(32):
        hidden = [math.tanh(w1[h][line] + b1[h]) for h in range(HIDDEN)]
        logit = b2 + sum(w2[h] * hidden[h] for h in range(HIDDEN))
        probabilities.append(1 / (1 + math.exp(-logit)))
    return probabilities


def ranks(training, test) -> list[int]:
    result = []
    for position in range(16):
        probabilities = fit(training, position)
        losses = []
        for guess in range(0, 256, 8):
            counts, slow = line_totals(test, position, guess)
            loss = -sum(slow[line] * math.log(probabilities[line])
                        + (counts[line] - slow[line]) * math.log1p(-probabilities[line])
                        for line in range(32))
            losses.append(loss)
        actual = test[0][position] >> 3
        group_rank = 1 + sum(value < losses[actual] - 1e-9 for value in losses)
        result.append(1 + 8 * (group_rank - 1))
    return result


def main() -> None:
    t00 = aggregate(ROOT / "t00.tar.gz")
    t01 = aggregate(ROOT / "t01.tar.gz")
    results = (("t00", ranks(t01, t00)), ("t01", ranks(t00, t01)))
    output = Path(__file__).with_name("neural_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "mean_rank_256", *[f"byte_{i:02d}" for i in range(16)]])
        for name, byte_ranks in results:
            writer.writerow([name, sum(byte_ranks) / 16, *byte_ranks])
            print(name, f"mean rank {sum(byte_ranks)/16:.2f}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
