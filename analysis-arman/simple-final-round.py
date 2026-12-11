"""Simple final-round cache-collision attack (Bonneau & Mironov, CHES 2006, Sec. 6)."""
import numpy as np
from aeskeyschedule import reverse_key_schedule
from Crypto.Cipher import AES

from load_traces import BLIND_FILE, TRAIN_FILES, cleanup, load


def pair_averages(ct, t, i, j):
    """Sort traces into 256 buckets by d = c_i ^ c_j, return the average time of each bucket."""
    d = ct[:, i] ^ ct[:, j]
    sums = np.bincount(d, weights=t, minlength=256)
    counts = np.bincount(d, minlength=256)
    # empty bucket -> +inf, so it can never be picked as the fastest (NaN would be, by argmin)
    return np.divide(sums, counts, out=np.full(256, np.inf), where=counts > 0)


def recover_key(data):
    pt, ct, t = data["pt"], data["ct"], data["t"]

    # Step 1: for j = 1..15, the fastest bucket gives k10_0 ^ k10_j
    delta = [0] * 16
    for j in range(1, 16):
        delta[j] = int(np.argmin(pair_averages(ct, t, 0, j)))

    # Step 2: try all 256 values of k10_0; check each candidate with one known (pt, ct)
    for g in range(256):
        k10 = bytes(g ^ delta[j] for j in range(16))
        k0 = reverse_key_schedule(k10, 10)
        if AES.new(k0, AES.MODE_ECB).encrypt(pt[0].tobytes()) == ct[0].tobytes():
            return k10, k0, delta
    return None, None, delta


def report(name, data):
    k10, k0, delta = recover_key(data)
    print(f"\n== {name}  ({len(data['t'])} traces) ==")
    print("deltas k10_0^k10_j :", " ".join(f"{x:02x}" for x in delta[1:]))

    true_k10 = data["rk"][10]
    if true_k10.any():  # training set: compare with the known key
        true_delta = true_k10[0] ^ true_k10
        ok = sum(delta[j] == true_delta[j] for j in range(1, 16))
        print(f"true deltas         :", " ".join(f"{x:02x}" for x in true_delta[1:]),
              f"   ({ok}/15 correct)")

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
