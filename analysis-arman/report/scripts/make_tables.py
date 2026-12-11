"""Generate LaTeX tables from the CSVs in results/.  Usage: make_tables.py RESULTS_DIR OUT_DIR"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

results, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

# ---- full K0 rankings: one 16x16 grid per key byte (rank 1 at top-left, row-major)
for attack in ("simple", "expanded"):
    rows = list(csv.reader(open(results / f"t11_blind_K0_rankings_{attack}.csv")))[1:]
    lines = []
    for row in rows:
        byte, values = int(row[0]), row[1:]
        assert len(values) == 256 and len(set(values)) == 256, f"byte {byte}: not a full ranking"
        lines.append((r"\noindent" if byte % 2 == 0 else "") + r"\begin{minipage}[t]{0.49\textwidth}\centering")
        lines.append(rf"\textbf{{Byte {byte}}} (rank 1 = \texttt{{0x{values[0]}}})\\[2pt]")
        lines.append(r"{\tiny\ttfamily\setlength{\tabcolsep}{1.35pt}")
        lines.append(r"\begin{tabular}{r|" + "c" * 16 + "}")
        for r in range(16):
            cells = values[16 * r:16 * r + 16]
            if r == 0:
                cells = [rf"\textbf{{{cells[0]}}}"] + cells[1:]
            lines.append(f"{16 * r + 1:3d} & " + " & ".join(cells) + r" \\")
        lines.append(r"\end{tabular}}")
        lines.append(r"\end{minipage}" + (r"\par\medskip" if byte % 2 else r"\hfill"))
    (out / f"rankings_{attack}.tex").write_text("\n".join(lines) + "\n")

# ---- rank vs traces summary (blind dataset, mean rank only)
agg = defaultdict(list)
for r in csv.DictReader(open(results / "rank_vs_traces.csv")):
    if r["dataset"] == "t11_blind":
        agg[(r["attack"], int(r["n_raw"]))].append(float(r["mean_rank"]))
sizes = sorted({n for _, n in agg})


def fmt(vals):
    m = sum(vals) / len(vals)
    return r"\textbf{1}" if m < 1.5 else f"{m:.0f}"


lines = [r"\begin{tabular}{lcc}", r"\toprule", r"Raw traces & Simple & Expanded \\", r"\midrule"]
for n in sizes:
    lines.append(rf"$2^{{{n.bit_length() - 1}}}$ & {fmt(agg[('simple', n)])} & {fmt(agg[('expanded', n)])} \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(out / "rank_vs_traces.tex").write_text("\n".join(lines) + "\n")
print("tables written to", out)
