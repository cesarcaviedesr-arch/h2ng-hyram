"""
WEEK 3 - First automated batch: scenarios generated from the specification,
executed by runner.py, stored with a run log. No manual steps.

    python scripts/run_batch.py --design oat+fact --workers 4
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from h2ng.scenarios import load_spec, one_at_a_time, full_factorial
from h2ng.runner import run_batch, environment_info
from h2ng.store import new_batch_dir, save_scenarios, save_results

ap = argparse.ArgumentParser()
ap.add_argument("--spec", default=str(ROOT / "spec" / "scenarios.yaml"))
ap.add_argument("--design", default="oat+fact")
ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
ap.add_argument("--no-flux-distances", action="store_true")
args = ap.parse_args()

spec = load_spec(args.spec)
scen = []
if "oat" in args.design:
    scen += one_at_a_time(spec)
if "fact" in args.design:
    scen += full_factorial(spec, ["x_h2", "leak_diam_m"])
uniq = {}
for s in scen:
    uniq.setdefault(s["scenario_id"], s)      # drop duplicates across designs
scen = list(uniq.values())

out = new_batch_dir(ROOT, args.design)
save_scenarios(out, scen)
print(f"{len(scen)} scenarios -> {out}  (workers={args.workers})")

t0 = time.time()
records = run_batch(scen, workers=args.workers, flux_distances=not args.no_flux_distances)
log = save_results(out, records, wall_time_s=round(time.time() - t0, 1), workers=args.workers,
                   spec_version=spec["version"], environment=environment_info())
print(json.dumps(log, indent=2))
