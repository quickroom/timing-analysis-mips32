"""Regenerate baseline validation on the two training datasets only."""

import subprocess
import sys

from common import ROOT


def main() -> None:
    for name in ("t00", "t01"):
        subprocess.run([sys.executable, str(ROOT / "validate_baseline.py"),
                        str(ROOT / f"{name}.tar.gz")], check=True)


if __name__ == "__main__":
    main()
