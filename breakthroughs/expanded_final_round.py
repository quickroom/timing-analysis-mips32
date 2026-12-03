"""Expanded final-round AES cache attack from the supplied project paper.

This implements equation (3) of the attached paper: a candidate pair
(k10[i], k10[j]) predicts a cache-line collision when
line(S^-1[C[i] XOR k10[i]]) == line(S^-1[C[j] XOR k10[j]]).

It can run on labeled training data or a blind archive. On labeled data it
reports the rank of the known k10 pair; on blind data it omits that rank and
returns only the local-search candidate.

The supplied PDF describes the attack and calls this the expanded final-round
attack. Full 120-pair processing is expensive; --pairs controls the number of
pairs (default 16 adjacent pairs, enough for a quick diagnostic). Use --pairs
120 for the full pair graph.
"""

import argparse
import csv
import json
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "load_data.py").exists():  # also support the copied t11 script
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT))
from load_data import load_dataset  # noqa: E402


def aes_sbox() -> list[int]:
    def mul(a: int, b: int) -> int:
        out = 0
        for _ in range(8):
            if b & 1:
                out ^= a
            a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 255
            b >>= 1
        return out
    def power(a: int, n: int) -> int:
        out = 1
        while n:
            if n & 1:
                out = mul(out, a)
            a = mul(a, a)
            n >>= 1
        return out
    values = []
    for value in range(256):
        x = power(value, 254) if value else 0
        values.append(x ^ ((x << 1 | x >> 7) & 255) ^ ((x << 2 | x >> 6) & 255)
                      ^ ((x << 3 | x >> 5) & 255) ^ ((x << 4 | x >> 4) & 255) ^ 0x63)
    return values


def load_arrays(path: Path, max_t: float | None = None) -> tuple[np.ndarray, np.ndarray, list[bytes]]:
    data = load_dataset(path)
    raw_timings = np.asarray([trace["t"] for trace in data["traces"]], dtype=np.float64)
    keep = np.ones(len(raw_timings), dtype=bool) if max_t is None else raw_timings <= max_t
    ciphertext = np.frombuffer(b"".join(bytes.fromhex(trace["ct"]) for index, trace in enumerate(data["traces"]) if keep[index]),
                               dtype=np.uint8).reshape((-1, 16))
    timings = raw_timings[keep]
    plaintext = [bytes.fromhex(trace["pt"]) for trace in data["traces"][:16]]
    key = bytes.fromhex(data["k10"])
    return ciphertext, timings, [key, *plaintext]


def pair_cost(ciphertext: np.ndarray, timings: np.ndarray, inverse: np.ndarray,
              i: int, j: int) -> np.ndarray:
    """Return a 256x256 conditional mean timing matrix for one byte pair."""
    left = ciphertext[:, i]
    right = ciphertext[:, j]
    flat = left.astype(np.int32) * 256 + right.astype(np.int32)
    counts = np.bincount(flat, minlength=65536).astype(np.float64).reshape(256, 256)
    sums = np.bincount(flat, weights=timings, minlength=65536).reshape(256, 256)
    # X[guess, ciphertext] is 1 when that candidate maps ciphertext to line l.
    lines = np.empty((256, 256), dtype=np.uint8)
    for guess in range(256):
        lines[guess] = inverse[np.arange(256) ^ guess] >> 3
    numerator = np.zeros((256, 256), dtype=np.float64)
    denominator = np.zeros((256, 256), dtype=np.float64)
    for line in range(32):
        x = (lines == line).astype(np.float64)
        numerator += x @ sums @ x.T
        denominator += x @ counts @ x.T
    return np.divide(numerator, denominator, out=np.full_like(numerator, np.inf), where=denominator > 0)


def rank_of(cost: np.ndarray, key_i: int, key_j: int) -> int:
    actual = cost[key_i, key_j]
    return 1 + int(np.sum(cost < actual - 1e-9))


def local_search(costs: dict[tuple[int, int], np.ndarray], initial: np.ndarray,
                 rounds: int = 10) -> tuple[np.ndarray, float]:
    key = initial.copy()
    def objective(candidate: np.ndarray) -> float:
        return float(sum(cost[key_i, key_j] for (key_i, key_j), cost in costs.items()
                         for _ in [0] if (key_i, key_j) and np.isfinite(cost[candidate[key_i], candidate[key_j]])))
    current = objective(key)
    for _ in range(rounds):
        changed = False
        for position in range(16):
            best_value, best_score = int(key[position]), current
            for value in range(256):
                candidate = key.copy()
                candidate[position] = value
                score = objective(candidate)
                if score < best_score:
                    best_value, best_score = value, score
            if best_value != key[position]:
                key[position], current, changed = best_value, best_score, True
        if not changed:
            break
    return key, current


def belief_propagation(costs: dict[tuple[int, int], np.ndarray], iterations: int = 12
                       ) -> tuple[np.ndarray, float]:
    """Min-sum belief propagation for the complete pairwise key graph."""
    incoming = {(node, neighbor): np.zeros(256, dtype=np.float64)
                for node in range(16) for neighbor in range(16) if node != neighbor}
    neighbors = {node: [] for node in range(16)}
    for i, j in costs:
        neighbors[i].append(j)
        neighbors[j].append(i)
    for _ in range(iterations):
        updated = {}
        for i in range(16):
            for j in neighbors[i]:
                edge = costs[(i, j)] if (i, j) in costs else costs[(j, i)].T
                unary = sum((incoming[(k, i)] for k in neighbors[i] if k != j),
                            start=np.zeros(256, dtype=np.float64))
                updated[(i, j)] = np.min(edge + unary[:, None], axis=0)
        incoming = updated
    candidate = np.zeros(16, dtype=np.uint8)
    for i in range(16):
        belief = sum((incoming[(k, i)] for k in neighbors[i]),
                     start=np.zeros(256, dtype=np.float64))
        candidate[i] = int(np.argmin(belief))
    objective = float(sum((costs[(i, j)] if (i, j) in costs else costs[(j, i)].T)[candidate[i], candidate[j]]
                          for i, j in costs))
    return candidate, objective


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", default="t00", choices=("t00", "t01", "t11_blind"))
    parser.add_argument("--pairs", type=int, default=16, choices=(16, 120))
    parser.add_argument("--max-factor", type=float, default=None,
                        help="Keep t <= factor * dataset minimum; paper recommends 2")
    parser.add_argument("--starts", type=int, default=8,
                        help="Coordinate-descent starts; use more for blind search")
    parser.add_argument("--cost", choices=("mean", "squared", "rank", "weight"), default="squared",
                        help="Pair-table objective; paper's Appendix D uses squared distance from minimum")
    parser.add_argument("--threshold", type=int, default=16,
                        help="Number of lowest-mean candidates receiving positive threshold weight")
    parser.add_argument("--optimizer", choices=("local", "bp", "both"), default="both")
    args = parser.parse_args()
    inverse = np.asarray([0] * 256, dtype=np.uint8)
    sbox = aes_sbox()
    for index, value in enumerate(sbox):
        inverse[value] = index
    pairs = [(i, (i + 1) % 16) for i in range(16)] if args.pairs == 16 else [(i, j) for i in range(16) for j in range(i + 1, 16)]
    results = []
    names = (args.dataset,)
    for name in names:
        raw = load_dataset(ROOT / f"{name}.tar.gz")
        minimum = min(trace["t"] for trace in raw["traces"])
        del raw
        maximum = None if args.max_factor is None else args.max_factor * minimum
        ciphertext, timings, metadata = load_arrays(ROOT / f"{name}.tar.gz", maximum)
        key_is_known = metadata[0] != b"\x00" * 16
        true_key = np.frombuffer(metadata[0], dtype=np.uint8)
        costs = {}
        for pair_index, (i, j) in enumerate(pairs, 1):
            print(f"{name}: pair {pair_index}/{len(pairs)} ({i},{j})", flush=True)
            costs[(i, j)] = pair_cost(ciphertext, timings, inverse, i, j)
            if key_is_known:
                results.append([name, i, j, rank_of(costs[(i, j)], int(true_key[i]), int(true_key[j]))])
        if args.cost == "squared":
            costs = {pair: (matrix - np.nanmin(matrix)) ** 2 for pair, matrix in costs.items()}
        elif args.cost == "rank":
            costs = {pair: np.argsort(np.argsort(matrix, axis=None)).reshape(matrix.shape).astype(np.float64)
                     for pair, matrix in costs.items()}
        elif args.cost == "weight":
            # Expanded-final-round attack from the paper: retain only the
            # lowest tau candidates in each pair table, with higher weight
            # for lower conditional mean timing.  We minimize negative weight.
            tau = max(1, min(65536, int(args.threshold)))
            costs = {pair: -np.maximum(0, tau - np.argsort(np.argsort(matrix, axis=None))
                                       .reshape(matrix.shape)).astype(np.float64)
                     for pair, matrix in costs.items()}
        initial = np.asarray([int(np.argmin(costs[(i, (i + 1) % 16)]) // 256)
                             if (i, (i + 1) % 16) in costs else 0 for i in range(16)], dtype=np.uint8)
        candidates = []
        if args.optimizer in ("local", "both"):
            starts = [initial]
            rng = random.Random(20261202)
            starts.extend(np.asarray([rng.randrange(256) for _ in range(16)], dtype=np.uint8)
                          for _ in range(max(0, args.starts - 1)))
            candidates.extend(local_search(costs, start) for start in starts)
        if args.optimizer in ("bp", "both"):
            candidates.append(belief_propagation(costs))
        recovered, objective = min(candidates, key=lambda item: item[1])
        true_objective = (float(sum(cost[true_key[i], true_key[j]] for (i, j), cost in costs.items()))
                          if key_is_known else None)
        if key_is_known:
            print(f"{name}: true k10={true_key.tobytes().hex()}")
        print(f"{name}: local candidate={recovered.tobytes().hex()} objective={objective:.3f}; true objective={true_objective}")
        result = {"dataset": name, "pairs": len(pairs), "true_k10": true_key.tobytes().hex() if key_is_known else None,
                  "local_candidate_k10": recovered.tobytes().hex(),
                  "local_candidate_matches_k10": bool(np.array_equal(recovered, true_key)),
                  "true_objective": true_objective, "local_objective": objective}
        (ROOT / "breakthroughs" / f"{name}_expanded_final_round.json").write_text(json.dumps(result, indent=2) + "\n")
    output = ROOT / "breakthroughs" / f"{args.dataset}_expanded_final_pair_ranks.csv"
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "byte_i", "byte_j", "true_pair_rank"])
        writer.writerows(results)


if __name__ == "__main__":
    main()
