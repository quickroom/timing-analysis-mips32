"""Regenerate the first-round histogram comparisons on training keys only."""

import subprocess
import sys

from common import ROOT


if __name__ == "__main__":
    subprocess.run([sys.executable, str(ROOT / "experiments/first_round_histogram.py")], check=True)
