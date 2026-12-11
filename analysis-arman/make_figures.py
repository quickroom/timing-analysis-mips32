"""Report figures (besides times.png from plot_times.py):

  results/figures/bucket_dip.png      bucket averages for pair (0,1) on t00: main peak vs slow group
  results/figures/rank_vs_traces.png  mean K0 byte rank vs number of traces (needs rank_vs_traces.csv)
"""
import csv
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np

from load_traces import FIG_DIR, RESULTS_DIR, TRAIN_FILES, import_script, load

simple = import_script("simple-final-round.py")
FIG_DIR.mkdir(parents=True, exist_ok=True)

INK, MUTED = "#191919", "#9c9c9c"
BLUE, ORANGE = "#257de0", "#f47230"     # categorical slots 1, 2


def style(ax):
    ax.grid(True, color=MUTED, lw=0.4, alpha=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---- 1. the dip: bucket averages for pair (0,1), t00, two populations
d = load(TRAIN_FILES["t00"])
t, ct, k10 = d["t"].astype(float), d["ct"], d["rk"][10]
true = int(k10[0] ^ k10[1])
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6), sharey=False)
for ax, (label, mask) in zip(axes, [("main peak: t < 10,000", t < 10000),
                                    ("slow group: 10,000 <= t < 18,000", (t >= 10000) & (t < 18000))]):
    a = simple.pair_averages(ct[mask], t[mask], 0, 1)
    z = (a - a.mean()) / a.std()
    ax.bar(np.arange(256), z, width=0.9, color=BLUE)
    ax.bar([true], [z[true]], width=2.5, color=INK)
    ax.annotate(f"true $k^{{10}}_0 \\oplus k^{{10}}_1$ = 0x{true:02x}\n(z = {z[true]:.1f})",
                xy=(true, z[true]), xytext=(0.30, 0.10), textcoords="axes fraction",
                arrowprops=dict(arrowstyle="->", color=INK), fontsize=9, color=INK,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=MUTED, alpha=0.95))
    ax.set_title(f"t00, pair (0,1) - {label}  ({mask.sum():,} traces)", fontsize=10)
    ax.set_xlabel("bucket d = c0 xor c1")
    ax.set_ylabel("bucket average time (z-score)")
    ax.set_xlim(-2, 258)
    style(ax)
fig.tight_layout()
fig.savefig(FIG_DIR / "bucket_dip.png", dpi=150)
print("saved", FIG_DIR / "bucket_dip.png")

# ---- 2. rank vs traces
rows = list(csv.DictReader(open(RESULTS_DIR / "rank_vs_traces.csv")))
agg = defaultdict(list)
for r in rows:
    agg[(r["dataset"], r["attack"], int(r["n_raw"]))].append(float(r["mean_rank"]))
datasets = ["t00", "t01", "t11_blind"]
fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
for ax, name in zip(axes, datasets):
    for attack, color in [("simple", BLUE), ("expanded", ORANGE)]:
        ns = sorted(n for (dn, at, n) in agg if dn == name and at == attack)
        ys = [np.mean(agg[(name, attack, n)]) for n in ns]
        ax.plot(ns, ys, color=color, lw=2, marker="o", ms=8, label=attack)
    ax.axhline(128.5, color=MUTED, ls="--", lw=1)
    ax.text(2**18.6, 134, "random guessing", fontsize=8, color=INK, ha="center")
    ax.set_xscale("log", base=2)
    ax.set_title(name + (" (vs recovered key)" if name == "t11_blind" else ""), fontsize=10)
    ax.set_xlabel("raw traces collected")
    style(ax)
axes[0].set_ylabel("mean rank of true K0 byte (1 = best)")
axes[0].legend(frameon=False, loc="center left")
fig.tight_layout()
fig.savefig(FIG_DIR / "rank_vs_traces.png", dpi=150)
print("saved", FIG_DIR / "rank_vs_traces.png")
