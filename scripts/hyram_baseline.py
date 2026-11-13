"""
WEEK 1 - Reproduce the 8 Phase 1 scenarios (4 fuels x 2 seasons) with the
HyRAM+ 6.1 Python API and compare them with the GUI values of the thesis.

Usage (from the repository root):
    python scripts/hyram_baseline.py

Outputs:
    results/phase1/api_values.csv          every value computed by the API
    results/phase1/comparison.csv          GUI vs API, relative difference, status
    results/phase1/comparison_summary.csv  one line per quantity
    results/phase1/run_log.json            inputs, software versions, runtime
"""
import json
import math
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
warnings.filterwarnings("ignore")

import pandas as pd
import hyram.phys.api as api

from h2ng import phase1_reference as ref
from h2ng.runner import environment_info

OUT = ROOT / "results" / "phase1"
OUT.mkdir(parents=True, exist_ok=True)
TOL = 0.01          # 1 % = "Match"
TOL_CHECK = 0.05    # 1-5 % = "Small diff." ; > 5 % = "Mismatch"
C = ref.COMMON


def status(rel_diff):
    if rel_diff is None or math.isnan(rel_diff):
        return "No GUI value"
    a = abs(rel_diff)
    return "Match" if a <= TOL else ("Small diff." if a <= TOL_CHECK else "Mismatch")


rows, api_rows, t_start = [], [], time.time()
for fuel_name, comp in ref.FUELS.items():
    for season, t_amb in ref.SEASONS.items():
        t0 = time.time()
        amb = api.create_fluid("AIR", t_amb, C["amb_pres_pa"])
        rel = api.create_fluid(comp, C["rel_temp_k"], C["rel_pres_pa"])
        ang = math.radians(C["rel_angle_deg"])

        plume = api.analyze_jet_plume(amb, rel, C["leak_diam_m"], rel_angle=ang,
                                      dis_coeff=C["dis_coeff"], nozzle_model=C["nozzle"],
                                      create_plot=False)
        jf = api.jet_flame_analysis(amb, rel, C["leak_diam_m"], dis_coeff=C["dis_coeff"],
                                    rel_angle=ang, nozzle_key=C["nozzle"],
                                    rel_humid=C["rel_humid"], create_temp_plot=False,
                                    create_flux_plot=False,
                                    flux_coordinates=ref.FLUX_RECEPTORS)
        op = api.compute_overpressure("bst", ref.OVERP_RECEPTORS, amb, rel, C["leak_diam_m"],
                                      release_angle=ang, discharge_coefficient=C["dis_coeff"],
                                      nozzle_model=C["nozzle"], bst_flame_speed=C["bst_mach"],
                                      create_overpressure_plot=False, create_impulse_plot=False)
        key = (fuel_name, season)
        api_rows.append(dict(fuel=fuel_name, season=season,
                             mass_flow_kg_s=float(plume["mass_flow_rate"]),
                             lfl=float(list(plume["mole_frac_dists"])[0]),
                             lfl_streamline_m=float(plume["streamline_dists"][0]),
                             flame_length_m=float(jf[5]), radiant_fraction=float(jf[6]),
                             flam_mass_kg=float(op["flam_or_det_mass"]),
                             runtime_s=round(time.time() - t0, 2)))

        def add(quantity, receptor, gui, val, unit):
            rd = (val - gui) / gui if gui not in (None, 0) else float("nan")
            rows.append(dict(fuel=fuel_name, season=season, quantity=quantity,
                             receptor=receptor, unit=unit, gui=gui, api=val,
                             rel_diff_pct=round(100 * rd, 2), status=status(rd)))

        for r, g, v in zip(ref.FLUX_RECEPTORS, ref.HEAT_FLUX[key], jf[2]):
            add("heat_flux", str(tuple(r)), g / 1e3, float(v) / 1e3, "kW/m2")
        for r, g, v in zip(ref.OVERP_RECEPTORS, ref.OVERPRESSURE[key], op["overpressures"]):
            add("overpressure", str(tuple(r)), g / 1e3, float(v) / 1e3, "kPa")
        for r, g, v in zip(ref.OVERP_RECEPTORS, ref.IMPULSE[key], op["impulses"]):
            add("impulse", str(tuple(r)), g / 1e3, float(v) / 1e3, "kPa*s")
        add("flammable_mass", "-", ref.FLAM_MASS.get(key), float(op["flam_or_det_mass"]), "kg")
        add("lfl_streamline", "-", ref.LFL_DIST.get(key),
            float(plume["streamline_dists"][0]), "m")
        print(f"{fuel_name:4s} {season:6s} done in {time.time() - t0:5.2f} s")

cmp_df = pd.DataFrame(rows)
cmp_df.to_csv(OUT / "comparison.csv", index=False)
pd.DataFrame(api_rows).to_csv(OUT / "api_values.csv", index=False)

valid = cmp_df[cmp_df.status != "No GUI value"]
summary = (valid.assign(abs_diff=valid.rel_diff_pct.abs())
           .groupby("quantity")
           .agg(n=("abs_diff", "size"), max_abs_diff_pct=("abs_diff", "max"),
                n_match=("status", lambda s: (s == "Match").sum()),
                n_small=("status", lambda s: (s == "Small diff.").sum()),
                n_mismatch=("status", lambda s: (s == "Mismatch").sum())))
summary.to_csv(OUT / "comparison_summary.csv")

log = dict(script="hyram_baseline.py", started=time.strftime("%Y-%m-%d %H:%M:%S"),
           total_runtime_s=round(time.time() - t_start, 1), inputs=C,
           seasons=ref.SEASONS, fuels=ref.FUELS, environment=environment_info())
(OUT / "run_log.json").write_text(json.dumps(log, indent=2))

print("\n", summary.to_string())
print(f"\nTotal: {time.time() - t_start:.1f} s  ->  {OUT}")
