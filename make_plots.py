"""Regenerate both validation plots and display them in a browser.

Run: python3 make_plots.py
Use --no-show to save the plots and HTML page without opening a browser.
"""

import argparse
import subprocess
import sys
import webbrowser
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-show", action="store_true", help="Generate files without opening a browser")
    args = parser.parse_args()

    project = Path(__file__).resolve().parent
    output_dir = project / "validation"
    output_dir.mkdir(exist_ok=True)

    # Separate processes keep only one million-trace dataset in memory at a time.
    for name in ("t00", "t01"):
        subprocess.run(
            [sys.executable, str(project / "validate_baseline.py"),
             str(project / f"{name}.tar.gz"), "--output-dir", str(output_dir)],
            check=True,
        )
    subprocess.run([sys.executable, str(project / "score_improved.py")], check=True)
    subprocess.run([sys.executable, str(project / "plot_method_comparison.py")], check=True)

    page = output_dir / "plots.html"
    page.write_text("""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AES baseline validation plots</title>
  <style>
    body { max-width: 1240px; margin: 32px auto; padding: 0 20px;
           font: 16px/1.5 system-ui, sans-serif; color: #17212b; }
    h1 { margin-bottom: 4px; }
    p { color: #46525e; }
    section { margin: 32px 0 48px; }
    img { display: block; max-width: 100%; height: auto; border: 1px solid #d8dee4; }
  </style>
</head>
<body>
  <h1>AES baseline validation</h1>
  <p>True-key rank versus number of traces. Lower ranks are better; eight key guesses tie per cache-line group.</p>
  <section><h2>t00</h2><img src="t00_ranks.svg" alt="t00 true-key ranks by trace count"></section>
  <section><h2>t01</h2><img src="t01_ranks.svg" alt="t01 true-key ranks by trace count"></section>
  <section><h2>Method comparison</h2><img src="method_comparison.svg" alt="Baseline and improved true-byte ranks"></section>
</body>
</html>
""", encoding="utf-8")
    print(f"Plots and page saved in {output_dir}", flush=True)
    if not args.no_show:
        if not webbrowser.open(page.as_uri()):
            print(f"Browser did not open automatically. Open {page} manually.")


if __name__ == "__main__":
    main()
