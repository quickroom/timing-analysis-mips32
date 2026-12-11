"""Linear-regression version of the final-round attack.

Model (Bonneau & Mironov, Sec. 4):  time = base + sum over pairs of  bonus * [collision in that pair]

With the key unknown, pair (0, j) collides when c_0 ^ c_j == k10_0 ^ k10_j, and that value is
one of 256. So each pair gets 256 one-hot features [c_0 ^ c_j == d], d = 0..255
(15 pairs x 256 = 3840 features), fitted jointly by least squares.
Within each pair's block, the most negative coefficient (largest time saving) = k10_0 ^ k10_j.
"""
import numpy as np
from aeskeyschedule import inv_sbox, reverse_key_schedule
from Crypto.Cipher import AES

from load_traces import BLIND_FILE, TRAIN_FILES, cleanup, load

INV_SBOX = np.array(inv_sbox, dtype=np.int64)   # AES inverse S-box


def fit_onehot_regression(ct, t, ridge=1.0):
    """Least squares t ~ sum_j beta[j, c_0 ^ c_j].  Returns beta, shape (15, 256)."""
    D = np.stack([ct[:, 0] ^ ct[:, j] for j in range(1, 16)], axis=1).astype(np.int64)  # N x 15
    y = t - t.mean()
    P, F = 15, 15 * 256

    # X^T X and X^T y built from counts: one-hot columns -> co-occurrence histograms
    XtX = np.zeros((F, F))
    Xty = np.zeros(F)
    for a in range(P):
        Xty[a * 256:(a + 1) * 256] = np.bincount(D[:, a], weights=y, minlength=256)
        for b in range(a, P):
            H = np.bincount(D[:, a] * 256 + D[:, b], minlength=65536).reshape(256, 256)
            XtX[a * 256:(a + 1) * 256, b * 256:(b + 1) * 256] = H
            XtX[b * 256:(b + 1) * 256, a * 256:(a + 1) * 256] = H.T

    beta = np.linalg.solve(XtX + ridge * np.eye(F), Xty)   # small ridge: one-hot blocks are collinear
    return beta.reshape(P, 256)


def key_from_deltas(delta, pt, ct):
    """Try all 256 k10_0; return (K10, K0) that encrypts pt[0] to ct[0]."""
    for g in range(256):
        k10 = bytes(g ^ delta[j] for j in range(16))
        k0 = reverse_key_schedule(k10, 10)
        if AES.new(k0, AES.MODE_ECB).encrypt(pt[0].tobytes()) == ct[0].tobytes():
            return k10, k0
    return None, None


def r2_with_true_key(ct, t, k10):
    """Model check: how much time variance the 120 final-round collision flags explain."""
    x = INV_SBOX[ct ^ k10]                       # Te4 index used for each ciphertext byte
    pairs = [(i, j) for i in range(16) for j in range(i + 1, 16)]
    y = t - t.mean()
    out = {}
    for label, idx in [("same index", x), ("same cache line", x >> 3)]:
        X = np.stack([idx[:, i] == idx[:, j] for i, j in pairs], axis=1).astype(np.float64)
        X -= X.mean(axis=0)
        coef = np.linalg.solve(X.T @ X, X.T @ y)
        out[label] = 1 - ((y - X @ coef) ** 2).sum() / (y ** 2).sum()
    return out


def report(name, data):
    pt, ct, t = data["pt"], data["ct"], data["t"].astype(np.float64)
    beta = fit_onehot_regression(ct, t)
    delta = [0] + [int(np.argmin(beta[j - 1])) for j in range(1, 16)]

    # margin: how far the chosen coefficient sits below the rest of its block (in std devs)
    z = [(np.sort(b)[1] - b.min()) / b.std() for b in beta]

    print(f"\n== {name}  ({len(t)} traces) ==")
    print("deltas k10_0^k10_j :", " ".join(f"{x:02x}" for x in delta[1:]))
    print(f"gap best->2nd best (std devs): min {min(z):.2f}  median {np.median(z):.2f}")

    true_k10 = data["rk"][10]
    if true_k10.any():
        true_delta = true_k10[0] ^ true_k10
        ok = sum(delta[j] == true_delta[j] for j in range(1, 16))
        print("true deltas         :", " ".join(f"{x:02x}" for x in true_delta[1:]), f"   ({ok}/15 correct)")
        r2 = r2_with_true_key(ct, t, true_k10)
        print("R^2 of 120-pair collision model with true key:",
              ", ".join(f"{k} {v:.2%}" for k, v in r2.items()))

    k10, k0 = key_from_deltas(delta, pt, ct)
    if k10 is None:
        print("no candidate matched the known plaintext/ciphertext")
    else:
        print("recovered K10 :", k10.hex())
        print("recovered K0  :", k0.hex())
        if true_k10.any():
            print("true K0       :", data["key"].tobytes().hex())


if __name__ == "__main__":
    for name, path in TRAIN_FILES.items():
        report(name, cleanup(load(path)))
    report("t11_blind", cleanup(load(BLIND_FILE)))
