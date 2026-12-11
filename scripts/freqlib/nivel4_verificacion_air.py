"""
FREQUENCY LIBRARY - LEVEL 4: risk (AIR) of the 8 blend libraries vs % H2,
verification, curve fit and comparison with CSA Z662.

Numerical method (superposition). In HyRAM+ the risk is linear in the leak
frequencies: for each leak size s,
      PLL_s = F_s * c_s(x)
where F_s = total leak frequency of the station at size s (1/yr) and
c_s(x) = expected fatalities per leak of size s, which depends only on the
PHYSICS of the blend (jet, ignition, fire, overpressure, occupants).
AIR = k * PLL with k fixed by the occupants. So ONE QRA per blend gives c_s(x),
and the AIR of ANY library is   AIR = k * sum_s F_s(library, x) * c_s(x).
This is verified below against full HyRAM+ QRAs that receive the blend
library directly (create_component_set(frequencies=...), official API).

Checks:
  V1  superposition = direct HyRAM+ QRA (all 8 libraries at 20 % H2, and R4 at 100 %)
  V2  x = 0 reproduces Laura CH4 summer (all libraries), x = 1 Laura H2 summer (R1, R2)
Fit: AIR(x)/AIR(0) = 1 + b1*x + b2*x^2 on 0-40 % H2 (least squares), with R^2.

Requires Level 3 output (results/freqlib/nivel3_libreria_mezclas.csv).
Configuration = Laura's QRA (src/h2ng/qra.py, read only), summer 303.15 K.

    python scripts/freqlib/nivel4_verificacion_air.py
About 17 QRA runs (5-20 s each).
Output (results/freqlib/): nivel4_air_librerias.csv, nivel4_ajuste.csv, nivel4_air_librerias.png
"""
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import hyram.qra.analysis as qa
import hyram.qra.component as comp
import hyram.qra.component_failure as cf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from h2ng.qra import COMPONENTS, occupants, QRA_DEFAULTS, PIPE_INNER_DIAM_M, LAURA_SEED

OUT = ROOT / "results" / "freqlib"
LIB_CSV = OUT / "nivel3_libreria_mezclas.csv"
if not LIB_CSV.exists():
    sys.exit("Run Level 3 first: python scripts/freqlib/nivel3_libreria_mezclas.py")

T_SUMMER = 303.15
SIZES = [0.01, 0.1, 1.0, 10.0, 100.0]
CSA_ACCEPTABLE, CSA_TOLERABLE = 1e-6, 1e-4
LAURA = {"ch4": 1.036e-07, "h2": 2.282e-10}       # thesis App. D, Figs. D-6 and D-4
LOCS, HOURS = occupants(LAURA_SEED)
NO_VEHICLES = dict(num_vehicles=0, daily_fuelings=0, vehicle_days=0)

lib = pd.read_csv(LIB_CSV)
lib = lib[lib.component.isin(COMPONENTS)]
lib["label"] = lib.rule + " / " + lib.weight
LABELS = list(dict.fromkeys(lib.label))
X_H2 = sorted(lib.x_h2.unique())


def fuel_of(x):
    return "ch4" if x == 0 else ("h2" if x == 1 else {"H2": x, "CH4": 1 - x})


def qra(x, freqs=None, species=None):
    """Full HyRAM+ QRA. freqs: {component: [5 frequencies]} or None (species library)."""
    if freqs is None:
        cs = comp.create_component_set(list(COMPONENTS), list(COMPONENTS.values()), species=species)
    else:
        cs = comp.create_component_set(list(COMPONENTS), list(COMPONENTS.values()),
                                       frequencies=[list(freqs[c]) for c in COMPONENTS])
    return qa.conduct_analysis(
        pipe_inner_diam=PIPE_INNER_DIAM_M, amb_temp=T_SUMMER, rel_species=fuel_of(x),
        locations=LOCS, occupant_hours=HOURS, component_set=cs,
        failure_set=cf.create_failure_set(**NO_VEHICLES), create_plots=False, **QRA_DEFAULTS)


def library(label, x):
    d = lib[(lib.label == label) & (lib.x_h2 == x)]
    return {c: d[d.component == c].sort_values("leak_size_pct").freq_per_yr.values
            for c in COMPONENTS}


def station_F(freqs):
    return np.array([sum(COMPONENTS[c] * freqs[c][i] for c in COMPONENTS) for i in range(5)])


# HyRAM+ result: leak_results[s]["result_dicts"] = shutdown, no ignition,
# jet fire, explosion, total; their "pll" are fractions of the total PLL.
# ---- 1. one QRA per blend -> consequence per leak c_s(x) --------------------
t0, n = time.time(), 0
cons, kfac = {}, None
print("1) One QRA per blend (CH4 library) to get the consequence per leak c_s(x):")
for x in X_H2:
    r = qra(x, species="ch4")
    n += 1
    # leak_results[s]["result_dicts"][-1]["pll"] is the FRACTION of total PLL from size s
    share = np.array([lr["result_dicts"][-1]["pll"] for lr in r["leak_results"]])
    freq = np.array([lr["frequency"] for lr in r["leak_results"]])
    cons[x] = r["total_pll"] * share / freq
    kfac = r["air"] / r["total_pll"]
    jet = sum(lr["result_dicts"][2]["pll"] for lr in r["leak_results"])
    print(f"   [{n:2d}] x_h2 = {x:4.2f}  AIR(CH4 lib) = {r['air']:.4e}"
          f"   rupture share = {100 * share[4]:.2f} %   jet-fire share = {100 * jet:.1f} %")

# ---- 2. AIR of every library by superposition -------------------------------
rows = []
for label in LABELS:
    for x in X_H2:
        F = station_F(library(label, x))
        rows.append({"library": label, "x_h2": x, "AIR": kfac * float(F @ cons[x]),
                     "F_rupture_per_yr": F[4]})
air = pd.DataFrame(rows)
air.to_csv(OUT / "nivel4_air_librerias.csv", index=False, float_format="%.6g")
tab = air.pivot(index="library", columns="x_h2", values="AIR").loc[LABELS]

# ---- 3. verification --------------------------------------------------------
print("\n2) V1: superposition vs full HyRAM+ QRA with the blend library injected:")
worst = 0.0
for label, x in [(lb, 0.20) for lb in LABELS] + [("R4_physical / -", 1.0)]:
    r = qra(x, freqs=library(label, x))
    n += 1
    sup = tab.loc[label, x]
    err = 100 * (sup - r["air"]) / r["air"]
    worst = max(worst, abs(err))
    print(f"   [{n:2d}] {label:22s} x = {x:.2f}  HyRAM+ {r['air']:.4e}  superposition {sup:.4e}  ({err:+.1e} %)")
print(f"   max difference = {worst:.1e} %  ->  {'OK' if worst < 1e-6 else 'CHECK'}")

print("\n3) V2: end points against Laura (Phase 1):")
e0 = (tab[0.0] / LAURA["ch4"] - 1).abs().max() * 100
e1 = (tab.loc[[l for l in LABELS if l.startswith(("R1", "R2"))], 1.0] / LAURA["h2"] - 1).abs().max() * 100
print(f"   x = 0, all 8 libraries vs Laura CH4 1.036e-7: max diff {e0:.2f} %  {'OK' if e0 < 0.1 else 'CHECK'}")
print(f"   x = 1, R1 and R2 vs Laura H2 2.282e-10:        max diff {e1:.2f} %  {'OK' if e1 < 0.1 else 'CHECK'}")

# ---- 4. results, fit, CSA ---------------------------------------------------
print("\n4) AIR (fatalities per person-year), summer, Laura's station:")
print(tab.to_string(float_format="%.3g"))

fits = []
for label in LABELS:
    d = air[(air.library == label) & (air.x_h2 <= 0.40)]
    xs, ys = d.x_h2.values, d.AIR.values / tab.loc[label, 0.0]
    A = np.vstack([xs, xs ** 2]).T                  # fit through 1 at x = 0
    (b1, b2), *_ = np.linalg.lstsq(A, ys - 1, rcond=None)
    pred = 1 + b1 * xs + b2 * xs ** 2
    r2 = 1 - np.sum((ys - pred) ** 2) / np.sum((ys - ys.mean()) ** 2)
    fits.append({"library": label, "b1": b1, "b2": b2, "R2": r2,
                 "AIR_20pct_vs_CH4": tab.loc[label, 0.20] / tab.loc[label, 0.0],
                 "max_AIR_0_40": d.AIR.max(),
                 "margin_to_CSA_acceptable": CSA_ACCEPTABLE / d.AIR.max()})
fits = pd.DataFrame(fits)
fits.to_csv(OUT / "nivel4_ajuste.csv", index=False, float_format="%.6g")
print("\n5) Fit AIR(x)/AIR(0) = 1 + b1*x + b2*x^2 on 0-40 % H2, and CSA margin:")
print(fits.to_string(index=False, float_format="%.3g"))
print(f"\n   CSA Z662 Annex B: acceptable < {CSA_ACCEPTABLE:.0e}. Highest AIR (0-40 % H2, any library)"
      f" = {fits.max_AIR_0_40.max():.2e}  ->  at least {fits.margin_to_CSA_acceptable.min():.1f}x below.")
print(f"\nTotal time {time.time() - t0:.0f} s, {n} QRA runs")

# ---- figure -----------------------------------------------------------------
style = {"R1": "-", "R2": "--", "R3": ":", "R4": "-."}
mark = {"molar": "o", "mass": "s", "energy": "^", "-": "D"}
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
for label in LABELS:
    r, w = label.split(" / ")
    d = air[(air.library == label) & (air.x_h2 <= 0.40)]
    ax[0].plot(d.x_h2 * 100, d.AIR, ls=style[r[:2]], marker=mark[w], ms=4, label=label.replace("_", " "))
    ax[1].plot(d.x_h2 * 100, d.AIR / tab.loc[label, 0.0], ls=style[r[:2]], marker=mark[w], ms=4)
ax[0].axhline(CSA_ACCEPTABLE, color="tab:green", ls="--", lw=1)
ax[0].text(0.5, CSA_ACCEPTABLE * 1.15, "CSA acceptable 10$^{-6}$", color="tab:green", fontsize=8)
ax[0].set_yscale("log")
ax[0].set_ylim(5e-9, 3e-6)
ax[0].set_xlabel("H$_2$ in blend (% vol)")
ax[0].set_ylabel("AIR (fatalities per person-year)")
ax[0].set_title("AIR with the 8 blend libraries (summer)")
ax[0].legend(frameon=False, fontsize=7, loc="lower left")
ax[1].axhline(1, color="grey", lw=0.8)
ax[1].set_xlabel("H$_2$ in blend (% vol)")
ax[1].set_ylabel("AIR relative to pure CH$_4$")
ax[1].set_title("Physics + library effect, relative")
fig.tight_layout()
fig.savefig(OUT / "nivel4_air_librerias.png", dpi=150)
print(f"Saved in {OUT}: nivel4_air_librerias.csv, nivel4_ajuste.csv, nivel4_air_librerias.png")
