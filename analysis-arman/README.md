# analysis-arman: final-round cache-timing attacks on AES (MIPS32)

Recovers the AES-128 key of the week-11 blind dataset (`t11_blind`) from encryption times, following
Bonneau & Mironov, *Cache-Collision Timing Attacks Against AES*, CHES 2006 (Oct 2006):

| Script | What it does |
|---|---|
| `load_traces.py` | loads a `.tar.gz` dataset into numpy arrays; timing filter (`t < 10,000`) |
| `plot_times.py` | timing histograms and drift plot → `results/figures/times.png` |
| `simple-final-round.py` | simple final-round attack (paper Sec. 6): buckets by `c_i ⊕ c_j` |
| `expanded-final-round.py` | expanded final-round attack (paper Sec. 7): same-cache-line collisions |
| `linear-regression.py` | the simple attack written as a least-squares fit + R² model check (paper Sec. 4) |
| `rankings.py` | K0 rankings (16 bytes × 256 candidates) for both attacks + rank vs. number of traces |
| `make_figures.py` | report figures `bucket_dip.png`, `rank_vs_traces.png` |
| `report/` | LaTeX report, built with `make` |

**Result:** `K0 = ff418fff04b26dda29b32b5849a6f1b9` (`K10 = 30bfd5db843251e52c3d452e7522a7c2`).

## 1. Install

Python ≥ 3.10.

```sh
python3 -m venv .venv
source .venv/bin/activate          # fish: source .venv/bin/activate.fish
pip install numpy matplotlib pycryptodome aeskeyschedule
```

- `aeskeyschedule`: AES key schedule and its inverse (`reverse_key_schedule(k10, 10)` gives K0).
- `pycryptodome`: AES encryption, to check a candidate key against a known plaintext/ciphertext.

## 2. Data (not included)

Put the archives in `data/` next to these scripts (or point `TIMING_DATA_DIR` at their folder):

```
data/t00.tar.gz   data/t01.tar.gz   data/t11_blind.tar.gz
```

```sh
ln -s /path/to/the/archives data            # or:  export TIMING_DATA_DIR=/path/to/the/archives
```

## 3. Run

Each script runs on t00 and t01 (training, key known → validation) and on t11_blind.

```sh
python load_traces.py              # dataset summary                                   (~5 s)
python simple-final-round.py       # simple attack: deltas, K10, K0                    (~5 s)
python expanded-final-round.py     # expanded attack: pair ranks, K10, K0              (~10 s)
python linear-regression.py        # regression version + R² model check               (~15 s)
python plot_times.py               # results/figures/times.png                         (~10 s)
python rankings.py                 # results/*rankings*.csv, rank_vs_traces.csv        (~10 min)
python make_figures.py             # results/figures/bucket_dip.png, rank_vs_traces.png (~10 s)
```

## 4. Outputs (`results/`)

| File | Contents |
|---|---|
| `t11_blind_K0_rankings_simple.csv` | K0 rankings, simple attack: row = byte 0–15, columns = 256 values best → worst |
| `t11_blind_K0_rankings_expanded.csv` | same, expanded attack |
| `rank_vs_traces.csv` | per run: dataset, attack, raw traces, trial, kept traces, key found, rank of each true byte |
| `RANKINGS.md` | how K10 scores become K0 rankings, rank-vs-traces summary |
| `figures/` | `times.png`, `bucket_dip.png`, `rank_vs_traces.png` |

## 5. Report

```sh
cd report
make            # builds report.pdf (needs latexmk + pdflatex; tables are generated from ../results/*.csv)
make clean
```

The report reads figures from `results/figures/` and tables from `results/*.csv`, so run step 3 first
if those are missing.
