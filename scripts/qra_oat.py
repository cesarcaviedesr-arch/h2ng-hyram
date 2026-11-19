"""
WEEK 6 (SO3) - One-at-a-time sweep of the individual risk (AIR).

The QRA uses Laura's configuration (components, occupants, seed 4416226) and the
Joshi et al. (2025) frequency policy (CH4 frequencies for NG and blends).
Leak diameter is NOT swept here: the QRA takes the 5 HyRAM+ leak-size classes
(0.01-100 % of the pipe area) from the component set (DECISIONS D26).

    python scripts/qra_oat.py --workers 4
Output: runs/<date>_qra_oat/results.csv + run_log.json   (~20 blend QRAs, ~2 min each)
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from h2ng.scenarios import load_spec, _num
from h2ng.qra import run_qra
from h2ng.runner import environment_info
from h2ng.store import new_batch_dir, save_results

# spec name -> run_qra keyword
QRA_INPUTS = {"x_h2": None, "rel_pres_pa": "rel_pres", "amb_temp_k": None,
              "rel_temp_k": "rel_temp", "dis_coeff": "discharge_coeff", "rel_angle_deg": "rel_angle"}
X_H2_MAX = 0.20          # research question P1: blends up to 20 % H2


def scenarios(spec):
    base = {k: _num(spec["variables"][k]["baseline"]) for k in QRA_INPUTS}
    out = [{**base, "varied": "baseline"}]
    for k in QRA_INPUTS:
        for lvl in spec["variables"][k]["levels"]:
            lvl = _num(lvl)
            if k == "x_h2" and lvl > X_H2_MAX:
                continue
            if abs(lvl - base[k]) > 1e-12:
                out.append({**base, k: lvl, "varied": k})
    return out


def run_one(sc):
    import math
    x = float(sc["x_h2"])
    fuel = "ch4" if x == 0 else {"H2": x, "CH4": round(1 - x, 6)}
    kw = {QRA_INPUTS[k]: (math.radians(sc[k]) if k == "rel_angle_deg" else sc[k])
          for k in QRA_INPUTS if QRA_INPUTS[k]}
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
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    spec = load_spec(args.spec)
    scen = scenarios(spec)
    out = new_batch_dir(ROOT, "qra_oat")
    print(f"{len(scen)} QRA scenarios -> {out}  (workers={args.workers})")
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        recs = list(ex.map(run_one, scen))
    log = save_results(out, recs, wall_time_s=round(time.time() - t0, 1), workers=args.workers,
                       spec_version=spec["version"], freq_policy="joshi", seed=4416226,
                       environment=environment_info())
    print(json.dumps(log, indent=2))
