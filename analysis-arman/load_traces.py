"""Load the trace archives and apply the timing filter.

Data location: ./data next to this file, or the directory in the TIMING_DATA_DIR environment variable.
"""
import importlib.util
import json
import os
import tarfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("TIMING_DATA_DIR", HERE / "data"))
RESULTS_DIR = HERE / "results"
FIG_DIR = RESULTS_DIR / "figures"

TRAIN_FILES = {
    "t00": DATA_DIR / "t00.tar.gz",
    "t01": DATA_DIR / "t01.tar.gz",
}
BLIND_FILE = DATA_DIR / "t11_blind.tar.gz"   # week 11

# Keep only the main timing peak (~57% of traces). The 10k-18k peaks were measured on
# t00/t01 to carry no collision signal; including them hides the key.
TRAIN_CUT = 10000
BLIND_CUT = 10000


def hex_rows_to_array(hex_list):
    """List of 32-char hex strings -> (N, 16) uint8 array."""
    return np.frombuffer(bytes.fromhex("".join(hex_list)), dtype=np.uint8).reshape(-1, 16)


def load(path):
    """Read one .tar.gz dataset.

    Returns a dict:
      pt   : (N, 16) uint8   plaintexts
      ct   : (N, 16) uint8   ciphertexts
      t    : (N,)    int64   encryption times
      key  : (16,)   uint8   master key K0 (all zeros in blind files)
      rk   : (11, 16) uint8  round keys K0..K10 (all zeros in blind files)
    """
    with tarfile.open(path, "r:gz") as tar:
        member = next(m for m in tar.getmembers() if m.name.endswith(".json"))
        data = json.load(tar.extractfile(member))

    traces = data["traces"]
    return {
        "pt": hex_rows_to_array([tr["pt"] for tr in traces]),
        "ct": hex_rows_to_array([tr["ct"] for tr in traces]),
        "t": np.array([tr["t"] for tr in traces], dtype=np.int64),
        "key": hex_rows_to_array([data["k"]])[0],
        "rk": hex_rows_to_array([data[f"k{r}"] for r in range(11)]),
    }


def cleanup(trace_dict, cut=TRAIN_CUT):
    """Drop traces slower than `cut`."""
    mask = trace_dict["t"] < cut
    return {
        "pt": trace_dict["pt"][mask],
        "ct": trace_dict["ct"][mask],
        "t": trace_dict["t"][mask],
        "key": trace_dict["key"],
        "rk": trace_dict["rk"],
    }


def import_script(filename):
    """Import a sibling script whose name has hyphens (e.g. simple-final-round.py)."""
    spec = importlib.util.spec_from_file_location(filename.replace("-", "_")[:-3], HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    for name, path in [*TRAIN_FILES.items(), ("t11_blind", BLIND_FILE)]:
        d = load(path)
        kept = cleanup(d)
        print(f"{name}: N={len(d['t'])}  kept(t<{TRAIN_CUT})={len(kept['t'])}  "
              f"key={d['key'].tobytes().hex()}  "
              f"t min/median/max={d['t'].min()}/{int(np.median(d['t']))}/{d['t'].max()}")
