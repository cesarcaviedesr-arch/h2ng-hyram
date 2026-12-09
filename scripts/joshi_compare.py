"""
WEEK 9 - Comparison with Joshi et al. (2025), RESS 264, 111422 (Sherwood Park, AB).

Joshi studied NG, B1 (20 % H2) and B2 (40 % H2) in a 2-in PE distribution line at
5.5 barg with PHAST/SAFETI + CFD, and the SAME leak frequencies for NG and blends.
They report, relative to NG: LFL distance +10 % (B1) / +25 % (B2) and individual
risk +21.2 % (B1) / +54.3 % (B2, commercial zone).

Here the same three fuels are run with HyRAM+ 6.1 at two pressures:
  10 bar abs (1.0e6 Pa)   = Phase 1 / project baseline
  5.5 barg   (6.51325e5 Pa) = Joshi network pressure (spec v1.1 level)
All other inputs stay at the v1.1 baseline (20 mm leak for the physics, Laura's
QRA configuration with CH4 frequencies for NG and blends, seed 4416226).

    python scripts/joshi_compare.py --workers 2
Output: runs/<date>_joshi_phys/, runs/<date>_joshi_qra/ and
        results/joshi/comparison.csv (change vs NG at each pressure, next to Joshi)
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

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from h2ng.scenarios import load_spec, _base, _finalize
from h2ng.runner import run_batch, environment_info
from h2ng.store import new_batch_dir, save_scenarios, save_results

X_H2 = [0.0, 0.20, 0.40]
PRESSURES = {"10 bar (base)": 1.0e6, "5.5 barg (Joshi)": 6.51325e5}
JOSHI = {0.20: {"lfl_pct": 10.0, "ir_pct": 21.2}, 0.40: {"lfl_pct": 25.0, "ir_pct": 54.3}}
QRA_KW = {"rel_pres_pa": "rel_pres", "rel_temp_k": "rel_temp",
          "dis_coeff": "discharge_coeff", "rel_angle_deg": "rel_angle"}


def physics_scenarios(spec):
    base = _base(spec)
    return [_finalize({**base, "rel_pres_pa": p, "x_h2": x}, design="joshi_w9")
            for p, x in itertools.product(PRESSURES.values(), X_H2)]


def qra_scenarios(spec):
    base = _base(spec)
    keep = ["rel_pres_pa", "rel_temp_k", "dis_coeff", "rel_angle_deg", "x_h2", "amb_temp_k"]
    return [{**{k: float(base[k]) for k in keep}, "rel_pres_pa": p, "x_h2": x}
            for p, x in itertools.product(PRESSURES.values(), X_H2)]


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


def comparison(phys: pd.DataFrame, qra: pd.DataFrame) -> pd.DataFrame:
    """Percent change of LFL distance and AIR vs NG (x_h2 = 0) at each pressure."""
    rows = []
    for label, p in PRESSURES.items():
        ph = phys[phys.rel_pres_pa.round() == round(p)].set_index("x_h2")
        qr = qra[qra.rel_pres_pa.round() == round(p)].set_index("x_h2")
        for x in X_H2:
            lfl, air = ph.loc[x, "lfl_x_max_m"], qr.loc[x, "air"]
            lfl0, air0 = ph.loc[0.0, "lfl_x_max_m"], qr.loc[0.0, "air"]
            rows.append({
                "pressure": label, "x_h2": x,
                "lfl_x_max_m": round(lfl, 3), "lfl_change_pct": round(100 * (lfl / lfl0 - 1), 1),
                "dist_4.7kw_m": round(ph.loc[x, "dist_4.7kw_m"], 3),
                "air": air, "air_change_pct": round(100 * (air / air0 - 1), 1),
                "joshi_lfl_change_pct": JOSHI.get(x, {}).get("lfl_pct", 0.0),
                "joshi_ir_change_pct": JOSHI.get(x, {}).get("ir_pct", 0.0),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=str(ROOT / "spec" / "scenarios.yaml"))
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    spec = load_spec(args.spec)

    scen = physics_scenarios(spec)
    out_p = new_batch_dir(ROOT, "joshi_phys")
    save_scenarios(out_p, scen)
    print(f"{len(scen)} physics scenarios -> {out_p}")
    t0 = time.time()
    recs = run_batch(scen, workers=args.workers)
    print(json.dumps(save_results(out_p, recs, wall_time_s=round(time.time() - t0, 1),
                                  workers=args.workers, spec_version=spec["version"],
                                  environment=environment_info()), indent=2))
    phys = pd.DataFrame(recs)

    scen = qra_scenarios(spec)
    out_q = new_batch_dir(ROOT, "joshi_qra")
    print(f"{len(scen)} QRA scenarios -> {out_q}  (blends take ~1 min each)")
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        recs = list(ex.map(run_qra_one, scen))
    print(json.dumps(save_results(out_q, recs, wall_time_s=round(time.time() - t0, 1),
                                  workers=args.workers, spec_version=spec["version"],
                                  freq_policy="joshi", seed=4416226,
                                  environment=environment_info()), indent=2))
    qra = pd.DataFrame(recs)

    res = ROOT / "results" / "joshi"
    res.mkdir(parents=True, exist_ok=True)
    comp = comparison(phys, qra)
    comp.to_csv(res / "comparison.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(comp)
