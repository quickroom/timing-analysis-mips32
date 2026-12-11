"""K0 byte rankings (all 256 candidates x 16 bytes) for the simple and expanded final-round attacks,
on the full blind set and on random subsets of N traces (rank vs. number of samples).

How K10 scores become K0 rankings
---------------------------------
1. Each attack gives a cost table C[16, 256] (lower = more likely):
     simple   : row 0 = all zeros (k10_0 is not observable), row j = z-score of bucket avg for delta_j = k10_0 ^ k10_j
     expanded : row j = min-marginal for k10_j from the 15 pair tables (0, j)
2. Key enumeration: full candidates in increasing total cost (best-first search), M of them.
3. Each candidate -> K10 -> reverse key schedule -> K0, and checked with AES on one known (pt, ct).
   A candidate that passes the check is moved to the front.
4. K0 byte i ranking = order in which each value first appears at byte i in that candidate list;
   values that never appear go last, in numeric order.
"""
import csv
import heapq
import os

import numpy as np
from aeskeyschedule import reverse_key_schedule
from Crypto.Cipher import AES

from load_traces import BLIND_FILE, RESULTS_DIR, TRAIN_FILES, cleanup, import_script, load

pair_averages = import_script("simple-final-round.py").pair_averages
pair_table = import_script("expanded-final-round.py").pair_table

OUT_DIR = RESULTS_DIR
M = 8192                       # number of enumerated full-key candidates
SIZES = [2**13, 2**14, 2**15, 2**16, 2**17, 2**18, 2**19]   # raw traces per subset (+ full set)
TRIALS = 5
BLIND_K0 = bytes.fromhex("ff418fff04b26dda29b32b5849a6f1b9")  # key recovered from the full blind set


# ---------------------------------------------------------------- cost tables (one per attack)
def zscore(a):
    a = np.where(np.isfinite(a), a, np.nan)
    a = (a - np.nanmean(a)) / np.nanstd(a)
    return np.nan_to_num(a, nan=np.nanmax(a))          # empty bucket/cell -> worst cost


def simple_costs(ct, t):
    C = np.zeros((16, 256))                            # row 0: k10_0 unknown -> all tied
    for j in range(1, 16):
        C[j] = zscore(pair_averages(ct, t, 0, j))      # cost of delta_j = value
    return C


def expanded_costs(ct, t):
    T = [zscore(pair_table(ct, t, 0, j)) for j in range(1, 16)]   # T[j-1][g0, gj]
    best = np.stack([Tj.min(axis=1) for Tj in T])                  # best partner cost per g0
    score0 = best.sum(axis=0)                                      # cost of k10_0 = g0
    C = np.zeros((16, 256))
    C[0] = score0
    for j in range(1, 16):   # min over g0 of: cost of g0 from the other 14 pairs + this pair's cell
        C[j] = ((score0 - best[j - 1])[:, None] + T[j - 1]).min(axis=0)
    return C


def to_k10_simple(u):
    return bytes([u[0]] + [u[0] ^ u[j] for j in range(1, 16)])


def to_k10_expanded(u):
    return bytes(u)


# ---------------------------------------------------------------- enumeration and ranking
def enumerate_candidates(C, m=M):
    """Yield up to m 16-byte vectors in increasing total cost (best-first over per-byte ranked lists)."""
    order = np.argsort(C, axis=1, kind="stable")
    sc = np.take_along_axis(C, order, axis=1)
    start = (0,) * 16
    heap, seen = [(sc[:, 0].sum(), start)], {start}
    for _ in range(m):
        if not heap:
            return
        cost, r = heapq.heappop(heap)
        yield [int(order[i, r[i]]) for i in range(16)]
        for i in range(16):
            if r[i] < 255:
                nr = r[:i] + (r[i] + 1,) + r[i + 1:]
                if nr not in seen:
                    seen.add(nr)
                    heapq.heappush(heap, (cost - sc[i, r[i]] + sc[i, r[i] + 1], nr))


def k0_rankings(C, to_k10, pt0, ct0):
    """Returns (ranking[16][256] of K0 byte values, best first;  found K0 or None)."""
    cands, found = [], None
    for u in enumerate_candidates(C):
        k0 = reverse_key_schedule(to_k10(u), 10)
        if found is None and AES.new(k0, AES.MODE_ECB).encrypt(pt0) == ct0:
            found = k0
        else:
            cands.append(k0)
    if found is not None:
        cands.insert(0, found)
    ranking = []
    for i in range(16):
        seen = dict.fromkeys(k[i] for k in cands)                 # first-appearance order
        ranking.append(list(seen) + [v for v in range(256) if v not in seen])
    return ranking, found


def true_ranks(ranking, key):
    """1-based position of the true value of each byte (1 = best)."""
    return [ranking[i].index(key[i]) + 1 for i in range(16)]


ATTACKS = {"simple": (simple_costs, to_k10_simple), "expanded": (expanded_costs, to_k10_expanded)}


def run(data, attack):
    costs, to_k10 = ATTACKS[attack]
    C = costs(data["ct"], data["t"].astype(np.float64))
    return k0_rankings(C, to_k10, data["pt"][0].tobytes(), data["ct"][0].tobytes())


def subset(raw, idx):
    return {"pt": raw["pt"][idx], "ct": raw["ct"][idx], "t": raw["t"][idx], "key": raw["key"], "rk": raw["rk"]}


# ---------------------------------------------------------------- main
if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(2026)

    # 1) full blind rankings (the deliverable)
    blind = load(BLIND_FILE)
    for attack in ATTACKS:
        ranking, found = run(cleanup(blind), attack)
        path = f"{OUT_DIR}/t11_blind_K0_rankings_{attack}.csv"
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["byte"] + [f"rank{r}" for r in range(1, 257)])
            for i in range(16):
                w.writerow([i] + [f"{v:02x}" for v in ranking[i]])
        top = bytes(r[0] for r in ranking).hex()
        print(f"blind {attack:8s}: top candidate {top}  found={found is not None}  -> {path}")

    # 2) rank vs number of traces
    datasets = {name: load(p) for name, p in TRAIN_FILES.items()}
    datasets["t11_blind"] = blind
    rows = []
    for name, raw in datasets.items():
        key = BLIND_K0 if name == "t11_blind" else raw["key"].tobytes()
        N_all = len(raw["t"])
        for n in SIZES + [N_all]:
            for trial in range(1 if n == N_all else TRIALS):
                idx = np.arange(N_all) if n == N_all else np.sort(rng.choice(N_all, n, replace=False))
                d = cleanup(subset(raw, idx))
                for attack in ATTACKS:
                    with np.errstate(invalid="ignore", divide="ignore"):
                        ranking, found = run(d, attack)
                    r = true_ranks(ranking, key)
                    rows.append([name, attack, n, trial, len(d["t"]), int(found is not None),
                                 float(np.mean(r))] + r)
            for attack in ATTACKS:
                sel = [x for x in rows if x[0] == name and x[1] == attack and x[2] == n]
                print(f"{name:9s} {attack:8s} N={n:8d}  kept~{int(np.mean([x[4] for x in sel])):7d}  "
                      f"key found {sum(x[5] for x in sel)}/{len(sel)}  "
                      f"mean K0 byte rank {np.mean([x[6] for x in sel]):6.1f}", flush=True)

    path = f"{OUT_DIR}/rank_vs_traces.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "attack", "n_raw", "trial", "n_kept", "key_found", "mean_rank"]
                   + [f"rank_byte{i}" for i in range(16)])
        w.writerows(rows)
    print("saved", path)
