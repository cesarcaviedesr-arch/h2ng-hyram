"""
M2 completion criterion: ONE command regenerates the full dataset from the specification.

    python scripts/regenerate_all.py --workers 4

Steps (each one is also a script you can run alone):
  1. pytest                   regression vs Phase 1 (physics + Laura's 4 QRA cases)
  2. run_batch.py             physics batch  -> runs/<date>_oat+fact/
  3. qra_check.py             QRA 4 fuels x 2 seasons x 2 frequency sets -> results/qra/
  4. qra_oat.py               AIR one-at-a-time sweep -> runs/<date>_qra_oat/
  5. sensitivity_report.py    ranking + tornado -> results/sensitivity/, figures/w6/
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--skip-tests", action="store_true")
a = ap.parse_args()

steps = []
if not a.skip_tests:
    steps.append([sys.executable, "-m", "pytest", "-q"])
steps += [
    [sys.executable, "scripts/run_batch.py", "--workers", str(a.workers)],
    [sys.executable, "scripts/qra_check.py"],
    [sys.executable, "scripts/qra_oat.py", "--workers", str(a.workers)],
    [sys.executable, "scripts/sensitivity_report.py"],
]
t0 = time.time()
for cmd in steps:
    print("\n==>", " ".join(cmd[1:]), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"step failed: {' '.join(cmd[1:])}")
print(f"\nAll steps done in {(time.time() - t0) / 60:.1f} min")
