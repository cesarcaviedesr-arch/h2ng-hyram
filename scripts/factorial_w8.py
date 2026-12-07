"""
WEEK 8 (SO3, step 3) - Reduced full-factorial designs to study INTERACTIONS
between the dominant factors found with the one-at-a-time sweeps (week 6).

  physics : leak diameter x pressure x release angle x H2 fraction  (3^4 = 81 runs)
            outputs: LFL distance, distance to 4.7 kW/m2, overpressure at 10 m
  qra     : pressure x release angle x discharge coefficient x H2 fraction (3^4 = 81 QRAs)
            output: AIR (Laura's configuration, CH4 leak frequencies for NG/blends)
All other inputs stay at the v1.1 baseline. Levels are the min / middle / max
of the approved v1.1 ranges (H2 limited to 0-20 %, research question P1).

    python scripts/factorial_w8.py --part all --workers 4
Output: runs/<date>_factorial_phys/ and runs/<date>_factorial_qra/
"""
import argparse
import itertools
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from h2ng.scenarios import load_spec, _base, _finalize
from h2ng.runner import run_batch, environment_info
from h2ng.store import new_batch_dir, save_scenarios, save_results

PHYS_LEVELS = {"leak_diam_m": [0.006, 0.020, 0.0508],
               "rel_pres_pa": [2.41325e5, 6.51325e5, 1.0e6],
               "rel_angle_deg": [0, 45, 90],
               "x_h2": [0.0, 0.10, 0.20]}
QRA_LEVELS = {"rel_pres_pa": [2.41325e5, 6.51325e5, 1.0e6],
              "rel_angle_deg": [0, 45, 90],
              "dis_coeff": [0.6, 0.85, 1.0],
              "x_h2": [0.0, 0.10, 0.20]}
QRA_KW = {"rel_pres_pa": "rel_pres", "rel_temp_k": "rel_temp",
          "dis_coeff": "discharge_coeff", "rel_angle_deg": "rel_angle"}


def physics_scenarios(spec):
    base = _base(spec)
    return [_finalize({**base, **dict(zip(PHYS_LEVELS, combo))}, design="factorial_w8")
            for combo in itertools.product(*PHYS_LEVELS.values())]


def qra_scenarios(spec):
    base = _base(spec)
    keep = ["rel_pres_pa", "rel_temp_k", "dis_coeff", "rel_angle_deg", "x_h2", "amb_temp_k"]
    return [{**{k: float(base[k]) for k in keep}, **dict(zip(QRA_LEVELS, combo))}
            for combo in itertools.product(*QRA_LEVELS.values())]


def run_qra_one(sc):
    from h2ng.qra import run_qra
    x = float(sc["x_h2"])
    fuel = "ch4" if x == 0 else {"H2": x, "CH4": round(1 - x, 6)}
    kw = {QRA_KW[k]: (math.radians(sc[k]) if k == "rel_angle_deg" else sc[k]) for k in QRA_KW}
    rec = dict(sc)
    try:
        rec.update(run_qra(fuel, sc["amb_temp_k"], freq_species="joshi", **kw))
        rec["status"] = "ok"
    except Exception as exc:
        rec.update(status="error", error=f"{type(exc).__name__}: {exc}")
    return rec


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=str(ROOT / "spec" / "scenarios.yaml"))
    ap.add_argument("--part", choices=["physics", "qra", "all"], default="all")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    spec = load_spec(args.spec)

    if args.part in ("physics", "all"):
        scen = physics_scenarios(spec)
        out = new_batch_dir(ROOT, "factorial_phys")
        save_scenarios(out, scen)
        print(f"{len(scen)} physics scenarios -> {out}")
        t0 = time.time()
        recs = run_batch(scen, workers=args.workers)
        print(json.dumps(save_results(out, recs, wall_time_s=round(time.time() - t0, 1),
                                      workers=args.workers, spec_version=spec["version"],
                                      levels=PHYS_LEVELS, environment=environment_info()), indent=2))

    if args.part in ("qra", "all"):
        scen = qra_scenarios(spec)
        out = new_batch_dir(ROOT, "factorial_qra")
        print(f"{len(scen)} QRA scenarios -> {out}")
        t0 = time.time()
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            recs = list(ex.map(run_qra_one, scen))
        print(json.dumps(save_results(out, recs, wall_time_s=round(time.time() - t0, 1),
                                      workers=args.workers, spec_version=spec["version"],
                                      freq_policy="joshi", seed=4416226, levels=QRA_LEVELS,
                                      environment=environment_info()), indent=2))
