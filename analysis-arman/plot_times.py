import matplotlib.pyplot as plt
import numpy as np

from load_traces import BLIND_FILE, FIG_DIR, TRAIN_FILES, load

FIG_DIR.mkdir(parents=True, exist_ok=True)
OUT = FIG_DIR / "times.png"

INK = "#1f2937"      # text / reference lines
MUTED = "#9ca3af"    # gridlines
SERIES = "#257de0"   # the one data color

datasets = {name: load(path)["t"] for name, path in TRAIN_FILES.items()}
datasets["t11_blind"] = load(BLIND_FILE)["t"]

fig, axes = plt.subplots(len(datasets), 3, figsize=(16, 3.6 * len(datasets)))

for row, (name, t) in zip(axes, datasets.items()):
    cut = 2 * t.min()
    n_out = int((t > cut).sum())

    # 1) Full range, log y: the long tail of outliers becomes visible
    ax = row[0]
    ax.hist(t, bins=400, color=SERIES)
    ax.set_yscale("log")
    ax.axvline(cut, color=INK, ls="--", lw=1)
    ax.set_title(f"{name}: all times (log count)")
    ax.set_xlabel("t")
    ax.set_ylabel("# traces")

    # 2) Zoom into the bulk: shape of the "normal" distribution and where the cutoff sits
    ax = row[1]
    lo, hi = np.percentile(t, [0, 99.5])
    ax.hist(t[(t >= lo) & (t <= hi)], bins=300, color=SERIES)
    ax.set_yscale("log")
    if cut <= hi:
        ax.axvline(cut, color=INK, ls="--", lw=1)
    ax.set_title(f"{name}: zoom to 99.5th pct  ({n_out} > 2*min = {cut})")
    ax.set_xlabel("t")

    # 3) Time vs trace index: do outliers/drift cluster in time? (rolling percentiles)
    ax = row[2]
    w = 4096
    idx = np.arange(0, len(t) - w, w)
    blocks = np.stack([t[i:i + w] for i in idx])
    for q, a in [(50, 1.0), (90, 0.6), (99, 0.3)]:
        ax.plot(idx, np.percentile(blocks, q, axis=1), color=SERIES, alpha=a, lw=1.5,
                label=f"p{q}")
    ax.axhline(cut, color=INK, ls="--", lw=1, label="2*min")
    ax.set_title(f"{name}: time vs trace index (blocks of {w})")
    ax.set_xlabel("trace index")
    ax.legend(frameon=False, fontsize=8)

for ax in axes.flat:
    ax.grid(True, color=MUTED, lw=0.4, alpha=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

fig.tight_layout()
fig.savefig(OUT, dpi=110)
print("saved", OUT)
