"""Load the supplied trace datasets directly from .tar.gz or .json files.

Usage: python3 load_data.py [t00.tar.gz t01.tar.gz t11_blind.tar.gz]
"""

import argparse
import json
import tarfile
from pathlib import Path
from typing import Any


def load_dataset(path: str | Path) -> dict[str, Any]:
    """Return the complete JSON document; no extraction or packages required.

    Each dataset has over a million traces, so load one dataset at a time.
    """
    path = Path(path)
    if path.name.endswith(".tar.gz"):
        with tarfile.open(path, "r:gz") as archive:
            members = [m for m in archive.getmembers() if m.isfile() and m.name.endswith(".json")]
            if len(members) != 1:
                raise ValueError(f"Expected one JSON file in {path}, found {len(members)}")
            source = archive.extractfile(members[0])
            if source is None:
                raise ValueError(f"Cannot read {members[0].name} in {path}")
            with source:
                data = json.load(source)
    elif path.suffix == ".json":
        with path.open("r", encoding="utf-8") as source:
            data = json.load(source)
    else:
        raise ValueError(f"Expected a .tar.gz or .json file: {path}")

    if not isinstance(data, dict) or not isinstance(data.get("traces"), list):
        raise ValueError(f"Missing top-level traces array in {path}")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="Archives or extracted JSON files")
    args = parser.parse_args()
    paths = args.paths or [Path(__file__).with_name(f"{name}.tar.gz") for name in ("t00", "t01", "t11_blind")]

    for path in paths:
        data = load_dataset(path)
        traces = data["traces"]
        timings = [trace["t"] for trace in traces]
        key_hidden = all(data.get(f"k{i}") == "0" * 32 for i in range(11))
        print(f"{path.name}: {len(traces):,} traces; t range {min(timings)}..{max(timings)} CPU cycles; keys {'hidden' if key_hidden else 'present'}")


if __name__ == "__main__":
    main()
