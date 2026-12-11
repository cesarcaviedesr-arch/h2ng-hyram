"""
FREQUENCY LIBRARY - LEVEL 3: build H2-CH4 blend leak-frequency libraries
from the two HyRAM+ 6.1 pure-fuel libraries (gas phase).

HyRAM+ uses the median exp(mu) of each lognormal as the annual leak frequency
(see Level 1), so the rules below work on medians f = exp(mu).
For each component c, leak size s and blend x (mole fraction of H2):

  R1 linear     f = (1-a) f_CH4 + a f_H2            (average of frequencies)
  R2 geometric  ln f = (1-a) ln f_CH4 + a ln f_H2   (average of mu; result is
                                                    again a lognormal median)
  R3 envelope   f = max(f_CH4, f_H2) for x > 0      (conservative bound)
  R4 physical   f = f_CH4 * Q(x)/Q(CH4)             (same NG equipment; the
                same defect lets out more gas volume; Q = ideal-gas choked
                volume flow at standard conditions, Level 0)

  a = weight of H2, three options (Level 0, ideal gas):
      molar  a = x            (% vol, Amagat)
      mass   a = w(x)         (mass fraction)
      energy a = e(x)         (energy fraction, LHV)
  R1 and R2 are built with the three weights; R3 and R4 do not use a weight.
  -> 3 + 3 + 1 + 1 = 8 blend libraries.

Library-level checks printed at the end:
  E0  x = 0 gives exactly the CH4 library (all rules)
  E1  x = 1 gives exactly the H2 library (R1, R2 only; R3/R4 are not meant to)
  M   R1 and R2 move monotonically from CH4 to H2 as x grows
  B   R1 and R2 stay between the two pure libraries

Nothing in src/, tests/ or HyRAM+ is modified; this script only reads.

    python scripts/freqlib/nivel3_libreria_mezclas.py
Output (results/freqlib/):
  nivel3_libreria_mezclas.csv    long table: rule, weight, x, component, size, f (1/yr)
  nivel3_estacion_ruptura.csv    Laura's station: rupture (100 %) leaks/yr vs x per rule
  nivel3_libreria_mezclas.png    figure
"""
import math
import sys
from pathlib import Path

import CoolProp.CoolProp as CP
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from hyram.qra.defaults.component_leak_frequencies import get_leak_frequency_set_for_species

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from h2ng.qra import COMPONENTS          # Laura's station inventory (read only)

OUT = ROOT / "results" / "freqlib"
OUT.mkdir(parents=True, exist_ok=True)

SIZES = [0.01, 0.1, 1.0, 10.0, 100.0]
X_H2 = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 1.0]
R = 8.314462618
M = {"H2": 2.01588e-3, "CH4": 16.0428e-3}
LHV = {"H2": 119.96, "CH4": 50.03}
T_GAS = 288.15

# ---- ideal-gas helpers (same formulas as Level 0) ---------------------------
def weights(x):
    m_mix = x * M["H2"] + (1 - x) * M["CH4"]
    w = x * M["H2"] / m_mix
    e = w * LHV["H2"] / (w * LHV["H2"] + (1 - w) * LHV["CH4"])
    return {"molar": x, "mass": w, "energy": e}


def volume_flow_factor(x):
    """Q(x)/Q(CH4): choked volume flow at standard conditions, same hole and P.
    m ~ P*A*sqrt(g*M/(R*T))*k(g) and rho_std ~ M  ->  Q ~ sqrt(g/M)*k(g)."""
    def q(xx):
        cp = (xx * CP.PropsSI("CP0MOLAR", "T", T_GAS, "P", 1e5, "Hydrogen")
              + (1 - xx) * CP.PropsSI("CP0MOLAR", "T", T_GAS, "P", 1e5, "Methane"))
        g = cp / (cp - R)
        m_mix = xx * M["H2"] + (1 - xx) * M["CH4"]
        return math.sqrt(g / m_mix) * (2 / (g + 1)) ** ((g + 1) / (2 * (g - 1)))
    return q(x) / q(0.0)


# ---- pure libraries (medians) -----------------------------------------------
lib = {sp: get_leak_frequency_set_for_species(sp) for sp in ("ch4", "h2")}
# HyRAM+ stores mu = 999 where a library has no data (placeholder). Keep only
# the components with real data in BOTH libraries (exchanger: CH4 only;
# vaporizer, arm, extra1, extra2: none).
COMPS = [c for c in lib["ch4"] if (lib["ch4"][c][:, 0] < 100).all() and (lib["h2"][c][:, 0] < 100).all()]
print("Components with data in both libraries:", ", ".join(COMPS), "\n")
f_ch4 = {c: np.exp(lib["ch4"][c][:, 0]) for c in COMPS}
f_h2 = {c: np.exp(lib["h2"][c][:, 0]) for c in COMPS}

RULES = [("R1_linear", "molar"), ("R1_linear", "mass"), ("R1_linear", "energy"),
         ("R2_geometric", "molar"), ("R2_geometric", "mass"), ("R2_geometric", "energy"),
         ("R3_envelope", "-"), ("R4_physical", "-")]


def blend(rule, weight, x, c):
    a0, a1 = f_ch4[c], f_h2[c]
    if x == 0.0:
        return a0.copy()
    a = weights(x)[weight] if weight != "-" else None
    if rule == "R1_linear":
        return (1 - a) * a0 + a * a1
    if rule == "R2_geometric":
        return np.exp((1 - a) * np.log(a0) + a * np.log(a1))
    if rule == "R3_envelope":
        return np.maximum(a0, a1)
    if rule == "R4_physical":
        return a0 * volume_flow_factor(x)
    raise ValueError(rule)


rows = []
for rule, wt in RULES:
    for x in X_H2:
        for c in COMPS:
            for s, f in zip(SIZES, blend(rule, wt, x, c)):
                rows.append({"rule": rule, "weight": wt, "x_h2": x,
                             "component": c, "leak_size_pct": s, "freq_per_yr": f})
libdf = pd.DataFrame(rows)
libdf.to_csv(OUT / "nivel3_libreria_mezclas.csv", index=False, float_format="%.6g")

# ---- weights and physical factor -------------------------------------------
print("1) Weight given to H2 by each option, and the physical factor (ideal gas):")
wtab = pd.DataFrame([{"x_h2": x, **weights(x), "Q_factor_R4": volume_flow_factor(x)}
                     for x in X_H2])
print(wtab.to_string(index=False, float_format="%.4f"))

# ---- Laura's station, rupture (100 %) leaks per year ------------------------
st = libdf[libdf.component.isin(COMPONENTS) & (libdf.leak_size_pct == 100.0)].copy()
st["station"] = st.freq_per_yr * st.component.map(COMPONENTS)
rup = st.groupby(["rule", "weight", "x_h2"]).station.sum().reset_index()
rup["label"] = rup.rule + " / " + rup.weight
rup_w = rup.pivot(index="x_h2", columns="label", values="station")
rup_w.to_csv(OUT / "nivel3_estacion_ruptura.csv", float_format="%.6g")
ch4_rup = rup_w.iloc[0, 0]
print("\n2) Laura's station: rupture (100 %) leaks per year, relative to the CH4 library")
print("   (Level 2 showed ruptures carry 99.95 % of the AIR)")
print((rup_w / ch4_rup).T.to_string(float_format="%.3f"))

# ---- checks -----------------------------------------------------------------
print("\n3) Checks:")
ok = True
for rule, wt in RULES:
    for c in COMPS:
        if not np.allclose(blend(rule, wt, 0.0, c), f_ch4[c], rtol=1e-12):
            ok = False
print(f"   E0  x = 0 reproduces the CH4 library (all 8 libraries): {'OK' if ok else 'FAIL'}")
ok = all(np.allclose(blend(r, w, 1.0, c), f_h2[c], rtol=1e-12)
         for r, w in RULES[:6] for c in COMPS)
print(f"   E1  x = 1 reproduces the H2 library (R1, R2):            {'OK' if ok else 'FAIL'}")
mono = bnd = True
for r, w in RULES[:6]:
    for c in COMPS:
        arr = np.array([blend(r, w, x, c) for x in X_H2])          # (nx, 5)
        d = np.diff(arr, axis=0)
        up = f_h2[c] >= f_ch4[c]
        mono &= bool(np.all(np.where(up, d >= -1e-15, d <= 1e-15)))
        lo, hi = np.minimum(f_ch4[c], f_h2[c]), np.maximum(f_ch4[c], f_h2[c])
        bnd &= bool(np.all((arr >= lo * (1 - 1e-12)) & (arr <= hi * (1 + 1e-12))))
print(f"   M   R1, R2 monotonic between CH4 and H2:                 {'OK' if mono else 'FAIL'}")
print(f"   B   R1, R2 stay inside the two pure libraries:           {'OK' if bnd else 'FAIL'}")
print("   (R3 and R4 are not expected to give the H2 library at x = 1: R3 is a bound,")
print("    R4 keeps natural-gas equipment and only changes the gas.)")

# ---- figure -----------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
style = {"R1_linear": "-", "R2_geometric": "--", "R3_envelope": ":", "R4_physical": "-."}
mark = {"molar": "o", "mass": "s", "energy": "^", "-": "D"}
for lab in rup_w.columns:
    r, w = lab.split(" / ")
    ax[0].plot(rup_w.index * 100, rup_w[lab], ls=style[r], marker=mark[w], ms=4,
               label=lab.replace("_", " "))
ax[0].set_yscale("log")
ax[0].set_xlabel("H$_2$ in blend (% vol)")
ax[0].set_ylabel("Rupture (100 %) leaks per year")
ax[0].set_title("Laura's station, all 8 blend libraries")
ax[0].legend(frameon=False, fontsize=7)

sub = rup_w[rup_w.index <= 0.40] / ch4_rup
for lab in sub.columns:
    r, w = lab.split(" / ")
    ax[1].plot(sub.index * 100, sub[lab], ls=style[r], marker=mark[w], ms=4)
ax[1].axhline(1, color="grey", lw=0.8)
ax[1].set_xlabel("H$_2$ in blend (% vol)")
ax[1].set_ylabel("Relative to CH$_4$ library")
ax[1].set_title("Zoom 0-40 % H$_2$ (range of interest)")
fig.tight_layout()
fig.savefig(OUT / "nivel3_libreria_mezclas.png", dpi=150)
print(f"\nSaved in {OUT}: nivel3_libreria_mezclas.csv, nivel3_estacion_ruptura.csv, "
      "nivel3_libreria_mezclas.png")
