"""
FREQUENCY LIBRARY - LEVEL 2: risk band of the blend with each HyRAM+ library.

The PHYSICS is always that of the real blend (HyRAM+ computes jet, fire and
overpressure with the blend composition). Only the leak-frequency library
changes: CH4 library (what Joshi 2025 and the project use) or H2 library.
The two results bound the risk: the true blend library is unknown, but if it
lies between the two pure-fuel libraries, the risk lies inside this band.

Configuration = Laura's Phase 1 QRA (src/h2ng/qra.py, read only), summer
303.15 K, 10 bar, detection credit 0.9, seed 4416226.
Verification anchors (Laura, thesis App. D):
  x = 0 with CH4 library  -> AIR 1.036e-7 (Fig. D-6, GUI at 303 K)
  x = 1 with H2 library   -> AIR 2.282e-10 (Fig. D-4)

    python scripts/freqlib/nivel2_banda_riesgo.py
14 QRA runs (about 5-20 s each, depending on the PC).
Output (results/freqlib/): nivel2_banda_riesgo.csv and nivel2_banda_riesgo.png
"""
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from h2ng.qra import run_qra, LAURA_SEED   # read only

OUT = ROOT / "results" / "freqlib"
OUT.mkdir(parents=True, exist_ok=True)

T_SUMMER = 303.15
X_H2 = [0.0, 0.05, 0.10, 0.15, 0.20, 0.40, 1.0]
LIBS = ["ch4", "h2"]
CSA_ACCEPTABLE, CSA_TOLERABLE = 1e-6, 1e-4      # CSA Z662:23 Annex B.6.1.2.1
LAURA = {(0.0, "ch4"): 1.036e-07, (1.0, "h2"): 2.282e-10}


def fuel_of(x):
    if x == 0.0:
        return "ch4"
    if x == 1.0:
        return "h2"
    return {"H2": x, "CH4": 1 - x}


rows, t0 = [], time.time()
n = len(X_H2) * len(LIBS)
for x in X_H2:
    for lib in LIBS:
        r = run_qra(fuel_of(x), T_SUMMER, freq_species=lib, seed=LAURA_SEED)
        rows.append({"x_h2": x, "library": lib, **r})
        print(f"  [{len(rows):2d}/{n}] x_h2 = {x:4.2f}  library = {lib:3s}  "
              f"AIR = {r['air']:.3e}  ({r['runtime_s']} s)")

df = pd.DataFrame(rows)
df.to_csv(OUT / "nivel2_banda_riesgo.csv", index=False, float_format="%.6g")
air = df.pivot(index="x_h2", columns="library", values="air")

print(f"\nTotal time {time.time() - t0:.0f} s")
print("\nCheck against Laura (Phase 1):")
for (x, lib), ref in LAURA.items():
    got = air.loc[x, lib]
    print(f"  x = {x:.0f}, {lib.upper()} library: AIR = {got:.4e}  vs Laura {ref:.4e}"
          f"  ({100 * (got - ref) / ref:+.2f} %)")

air["band_ratio_ch4/h2"] = air["ch4"] / air["h2"]
base = air.loc[0.0]
air["physics_effect_ch4lib_%"] = 100 * (air["ch4"] / base["ch4"] - 1)
print("\nAIR (1/yr) with each library, and what moves the risk:")
print(air.to_string(float_format="%.3g"))
print("\n  band_ratio      = how many times the risk changes if only the library changes")
print("  physics_effect  = change vs pure CH4 when only the gas changes (CH4 library)")
print(f"\nCSA Z662 Annex B: acceptable < {CSA_ACCEPTABLE:.0e}, tolerable < {CSA_TOLERABLE:.0e}"
      f"  ->  max AIR here = {df.air.max():.2e}"
      f"  ({'all broadly acceptable' if df.air.max() < CSA_ACCEPTABLE else 'check'})")

# ---- which leak size carries the risk? (custom frequencies, official API) ----
# Same QRA, pure CH4, CH4 library, but keeping only some leak sizes. HyRAM+
# accepts user frequencies through create_component_set(frequencies=...).
import hyram.qra.analysis as qa
import hyram.qra.component as comp
import hyram.qra.component_failure as cf
from hyram.qra.defaults import get_default_leak_frequencies
from h2ng.qra import COMPONENTS, occupants, QRA_DEFAULTS, PIPE_INNER_DIAM_M

locs, hours = occupants(LAURA_SEED)
dflt = get_default_leak_frequencies("ch4", categories=list(COMPONENTS))
print("\nWhich leak size carries the risk (pure CH4, CH4 library):")
total = air.loc[0.0, "ch4"]
for label, keep in [("only 100 % (rupture)", [4]), ("only 0.01-10 %", [0, 1, 2, 3])]:
    freqs = [[v if i in keep else 0.0 for i, v in enumerate(dflt[c])] for c in COMPONENTS]
    cs = comp.create_component_set(list(COMPONENTS), list(COMPONENTS.values()), frequencies=freqs)
    r = qa.conduct_analysis(
        pipe_inner_diam=PIPE_INNER_DIAM_M, amb_temp=T_SUMMER, rel_species="ch4",
        locations=locs, occupant_hours=hours, component_set=cs,
        failure_set=cf.create_failure_set(num_vehicles=0, daily_fuelings=0, vehicle_days=0),
        create_plots=False, **QRA_DEFAULTS)
    print(f"  {label:22s} AIR = {r['air']:.3e}  ({100 * r['air'] / total:.2f} % of total)")

# ---- figure -----------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.5, 4.8))
xp = air.index * 100
ax.fill_between(xp, air["h2"], air["ch4"], color="tab:grey", alpha=0.15,
                label="band (unknown blend library)")
ax.plot(xp, air["ch4"], "o-", label="CH$_4$ library (Joshi / project)")
ax.plot(xp, air["h2"], "s-", label="H$_2$ library")
ax.axhline(CSA_ACCEPTABLE, color="tab:green", ls="--", lw=1)
ax.text(1, CSA_ACCEPTABLE * 1.3, "CSA acceptable 10$^{-6}$", color="tab:green", fontsize=8)
ax.axhline(CSA_TOLERABLE, color="tab:red", ls="--", lw=1)
ax.text(1, CSA_TOLERABLE * 1.3, "CSA tolerable 10$^{-4}$", color="tab:red", fontsize=8)
ax.set_yscale("log")
ax.set_ylim(1e-11, 1e-3)
ax.set_xlabel("H$_2$ in blend (% vol)")
ax.set_ylabel("AIR (fatalities per person-year)")
ax.set_title("Blend physics, two frequency libraries (Laura's station, summer)")
ax.legend(frameon=False, loc="center right", fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "nivel2_banda_riesgo.png", dpi=150)
print(f"\nSaved in {OUT}: nivel2_banda_riesgo.csv, nivel2_banda_riesgo.png")
