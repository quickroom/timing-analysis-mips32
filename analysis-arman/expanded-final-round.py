"""Expanded final-round cache-collision attack (Bonneau & Mironov, CHES 2006, Sec. 7).

For a pair of ciphertext bytes (i, j) and a guess of BOTH key bytes (g_i, g_j), compute the
Te4 index each trace used, and from it the cache line (8 entries = 32 bytes per line):

    line_i = S^-1[c_i ^ g_i] >> 3
    line_j = S^-1[c_j ^ g_j] >> 3
    predicted collision  <=>  line_i == line_j          (paper eq. 3)

Score of a guess = average time of the traces it predicts as collisions.
The correct (k10_i, k10_j) has the lowest average.
"""
import numpy as np
from aeskeyschedule import inv_sbox, reverse_key_schedule
from Crypto.Cipher import AES

from load_traces import BLIND_FILE, TRAIN_FILES, cleanup, load

INV_SBOX = np.array(inv_sbox, dtype=np.int64)

# LINE[g, c] = cache line of Te4 that ciphertext byte c came from, if the key byte is g
LINE = INV_SBOX[np.arange(256)[:, None] ^ np.arange(256)[None, :]] >> 3      # 256 x 256, values 0..31
# ONEHOT[g, L, c] = 1 if LINE[g, c] == L
ONEHOT = (LINE[:, None, :] == np.arange(32)[None, :, None]).astype(np.float64)  # 256 x 32 x 256


def pair_table(ct, t, i, j):
    """256 x 256 table: avg[g_i, g_j] = average time of traces where the guess predicts a line collision."""
    # Step A: sum and count of times for every (c_i, c_j) combination -- one pass over the traces
    flat = ct[:, i].astype(np.int64) * 256 + ct[:, j]
    S = np.bincount(flat, weights=t, minlength=65536).reshape(256, 256)   # S[c_i, c_j]
    N = np.bincount(flat, minlength=65536).reshape(256, 256).astype(np.float64)

    # Step B: for every g_i, group the c_i rows by their cache line:  A[g_i, L, c_j]
    A_S = (ONEHOT.reshape(256 * 32, 256) @ S).reshape(256, 32, 256)
    A_N = (ONEHOT.reshape(256 * 32, 256) @ N).reshape(256, 32, 256)

    # Step C: for every g_j, keep only c_j whose line equals line L:  sum over c_j of A[g_i, LINE[g_j, c_j], c_j]
    cols = np.arange(256)
    sums = A_S[:, LINE, cols].sum(axis=2)     # 256 (g_i) x 256 (g_j)
    counts = A_N[:, LINE, cols].sum(axis=2)
    return sums / counts


def recover_key(data):
    pt, ct, t = data["pt"], data["ct"], data["t"].astype(np.float64)

    # Step 1: one table per pair (0, j); standardise so the 15 tables are comparable
    tables = []
    for j in range(1, 16):
        T = pair_table(ct, t, 0, j)
        tables.append((T - T.mean()) / T.std())

    # Step 2: score each value of k10_0: for each pair, how low the best partner value goes; add up
    score0 = sum(T.min(axis=1) for T in tables)            # 256 values, lower = better
    order = np.argsort(score0)                              # k10_0 candidates, best first

    # Step 3: for each k10_0 candidate (best first), take the best partner in every pair; check with AES
    for g0 in order:
        k10 = bytes([int(g0)] + [int(np.argmin(T[g0])) for T in tables])
        k0 = reverse_key_schedule(k10, 10)
        if AES.new(k0, AES.MODE_ECB).encrypt(pt[0].tobytes()) == ct[0].tobytes():
            return k10, k0, tables, int(np.where(order == g0)[0][0])
    return None, None, tables, None


def report(name, data):
    k10, k0, tables, tried = recover_key(data)
    print(f"\n== {name}  ({len(data['t'])} traces) ==")

    true_k10 = data["rk"][10]
    if true_k10.any():  # training: where does the true (k10_0, k10_j) rank in each pair table?
        ranks = [int((T < T[true_k10[0], true_k10[j]]).sum()) for j, T in enumerate(tables, 1)]
        print("rank of true (k10_0, k10_j) among 65536 guesses (0 = best):", ranks)

    if k10 is None:
        print("no candidate matched the known plaintext/ciphertext")
    else:
        print(f"key found at k10_0 candidate #{tried + 1}")
        print("recovered K10 :", k10.hex())
        print("recovered K0  :", k0.hex())
        if true_k10.any():
            print("true K0       :", data["key"].tobytes().hex())


if __name__ == "__main__":
    for name, path in TRAIN_FILES.items():
        report(name, cleanup(load(path)))
    report("t11_blind", cleanup(load(BLIND_FILE)))
