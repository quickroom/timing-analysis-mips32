"""Compare duration filters and recording-order drift on t00 and t01."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

EXPERIMENTS = Path(__file__).resolve().parent
sys.path.insert(0, str(EXPERIMENTS.parent))
from load_data import load_dataset  # noqa: E402

DATASETS = ("t00", "t01")
BLOCK_SIZE = 4096


def median_or_none(values: np.ndarray) -> float | None:
    return float(np.median(values)) if values.size else None


def describe_filter(timing: np.ndarray, keep: np.ndarray) -> dict:
    retained = timing[keep]
    percentiles = {}
    iqr = mad = None
    if retained.size:
        levels = (5, 25, 50, 75, 95, 99)
        values = np.percentile(retained, levels)
        percentiles = {f"p{level:02d}": float(value) for level, value in zip(levels, values)}
        iqr = float(values[3] - values[1])
        mad = float(np.median(np.abs(retained - values[2])))

    blocks = []
    for start in range(0, timing.size, BLOCK_SIZE):
        stop = min(start + BLOCK_SIZE, timing.size)
        block = timing[start:stop][keep[start:stop]]
        blocks.append([int(block.size), median_or_none(block)])
    block_counts = [count for count, _ in blocks]
    block_medians = [median for _, median in blocks if median is not None]
    block_rates = [count / min(BLOCK_SIZE, timing.size - i * BLOCK_SIZE)
                   for i, count in enumerate(block_counts)]
    block_span = None
    if block_medians:
        p05, p95 = np.percentile(block_medians, (5, 95))
        block_span = float(p95 - p05)

    # Compare quarters in the original acquisition order before discarding rows.
    quarter = max(1, timing.size // 4)
    first = median_or_none(timing[:quarter][keep[:quarter]])
    last = median_or_none(timing[-quarter:][keep[-quarter:]])
    return {
        "retained_count": int(retained.size),
        "retained_fraction": float(retained.size / timing.size),
        "percentiles_cycles": percentiles,
        "iqr_cycles": iqr,
        "mad_cycles": mad,
        "block_retained_fraction_range": [min(block_rates), max(block_rates)],
        "block_median_p95_minus_p05_cycles": block_span,
        "first_quarter_median_cycles": first,
        "last_quarter_median_cycles": last,
        "last_minus_first_quarter_median_cycles": (
            last - first if first is not None and last is not None else None
        ),
        "blocks_in_acquisition_order": blocks,
    }


def analyze(timing: np.ndarray) -> dict:
    if not timing.size or np.any(timing <= 0):
        raise ValueError("Expected at least one positive timing measurement and no nonpositive values")
    minimum = int(timing.min())
    filters = (
        ("unfiltered", None, None),
        ("under_10000", "<", 10_000),
        ("under_18000", "<", 18_000),
        ("at_most_1_5_min", "<=", 1.5 * minimum),
        ("at_most_2_min", "<=", 2 * minimum),
        ("at_most_3_min", "<=", 3 * minimum),
    )
    results = {}
    for name, comparison, cutoff in filters:
        if cutoff is None:
            keep = np.ones(timing.shape, dtype=bool)
        elif comparison == "<":
            keep = timing < cutoff
        else:
            keep = timing <= cutoff
        results[name] = {
            "comparison": comparison,
            "cutoff_cycles": cutoff,
            **describe_filter(timing, keep),
        }
    return {"raw_count": int(timing.size), "minimum_cycles": minimum,
            "maximum_cycles": int(timing.max()), "filters": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True,
                        help="Directory containing t00.tar.gz and t01.tar.gz")
    args = parser.parse_args()
    results = {
        "measurement_unit": "CPU cycles",
        "block_size_raw_traces": BLOCK_SIZE,
        "block_fields": ["retained_count", "median_cycles"],
        "datasets": {},
    }
    for name in DATASETS:
        path = args.data_dir / f"{name}.tar.gz"
        traces = load_dataset(path)["traces"]
        timing = np.fromiter((trace["t"] for trace in traces), dtype=np.int64, count=len(traces))
        del traces
        results["datasets"][name] = analyze(timing)

    output = EXPERIMENTS / "timing_filter_results.json"
    output.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
