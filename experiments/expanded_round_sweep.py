"""Benchmark expanded final-round timing attack hyperparameters on t00/t01.

This is a training-only comparison. It reuses the expensive pair-cost tables
for each trace filter, then evaluates threshold-weighted and rank objectives
with min-sum belief propagation. It never reads blind labels.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / "breakthroughs"))
from expanded_final_round import (  # noqa: E402
    aes_sbox,
    belief_propagation,
    load_arrays,
    pair_cost,
)


def transformed(costs, kind: str, tau: int):
    out = {}
    for pair, matrix in costs.items():
        ranks = np.argsort(np.argsort(matrix, axis=None)).reshape(matrix.shape)
        if kind == "weight":
            out[pair] = -np.maximum(0, tau - ranks).astype(np.float64)
        elif kind == "rank":
            out[pair] = ranks.astype(np.float64)
        elif kind == "squared":
            out[pair] = (matrix - np.nanmin(matrix)) ** 2
        else:
            out[pair] = matrix
    return out


def run_one(name: str, factor: float, kinds: list[tuple[str, int]], inverse):
    path = DATA_ROOT / f"{name}.tar.gz"
    raw = load_arrays(path, None)
    minimum = float(np.min(raw[1]))
    del raw
    maximum = factor * minimum if factor else None
    ciphertext, timings, metadata = load_arrays(path, maximum)
    true = np.frombuffer(metadata[0], dtype=np.uint8)
    pairs = [(i, j) for i in range(16) for j in range(i + 1, 16)]
    costs = {}
    for n, (i, j) in enumerate(pairs, 1):
        print(f"{name} factor={factor or 'all'} pair {n}/120", flush=True)
        costs[(i, j)] = pair_cost(ciphertext, timings, inverse, i, j)
    rows = []
    for kind, tau in kinds:
        c = transformed(costs, kind, tau)
        candidate, objective = belief_propagation(c)
        rows.append([name, factor or "all", kind, tau, candidate.tobytes().hex(),
                     int(np.array_equal(candidate, true)), objective])
        print(rows[-1], flush=True)
    return rows


def main() -> None:
    sbox = aes_sbox()
    inverse = np.zeros(256, dtype=np.uint8)
    for i, v in enumerate(sbox):
        inverse[v] = i
    kinds = [("weight", t) for t in (16, 32, 64)]
    rows = []
    for name in ("t00", "t01"):
        for factor in (1.5, 3.0):
            rows.extend(run_one(name, factor, kinds, inverse))
    out = ROOT / "experiments" / "expanded_round_sweep_results.csv"
    with out.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["dataset", "filter_factor", "cost", "threshold",
                         "candidate_k10", "exact", "objective"])
        writer.writerows(rows)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
