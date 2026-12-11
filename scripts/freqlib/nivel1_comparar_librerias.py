"""
FREQUENCY LIBRARY - LEVEL 1: compare the HyRAM+ 6.1 leak-frequency libraries
for CH4 and H2 (gas phase), and what they mean for Laura's station.

What it does (read-only, nothing in src/, tests/ or HyRAM+ is modified):
  0. Evidence for "what HyRAM+ does not do for blends": asks HyRAM+ for the
     default frequencies of a blend and prints the error it raises.
  1. Reads (mu, sigma) of every component and the 5 leak sizes for CH4 and H2.
     HyRAM+ uses the MEDIAN of each lognormal, exp(mu), as the annual leak
     frequency (hyram/qra/defaults/__init__.py, get_default_leak_frequencies).
  2. Table of medians, means exp(mu + sigma^2/2) and the ratio CH4/H2.
  3. Leaks per year for Laura's station inventory (src/h2ng/qra.py COMPONENTS:
     10 valves, 2 instruments, 19 joints, 1 filter, 4 flanges, 404 m pipe),
     by leak size and by component, with each library. Cross-checked against
     the totals HyRAM+ itself builds (create_component_set).

    python scripts/freqlib/nivel1_comparar_librerias.py
Output (results/freqlib/):
  nivel1_libreria_completa.csv   all components x sizes, mu, sigma, median, mean, ratio
  nivel1_estacion_laura.csv      station leaks/yr by component and size, CH4 vs H2
  nivel1_librerias.png           figure
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import hyram
from hyram.qra import component as comp
from hyram.qra.defaults import get_default_leak_frequencies
from hyram.qra.defaults.component_leak_frequencies import get_leak_frequency_set_for_species

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from h2ng.qra import COMPONENTS          # Laura's station inventory (read only)

OUT = ROOT / "results" / "freqlib"
OUT.mkdir(parents=True, exist_ok=True)
SIZES = [0.01, 0.1, 1.0, 10.0, 100.0]    # % of flow area (HyRAM+ default leak sizes)
SIZE_LABEL = ["0.01%", "0.1%", "1%", "10%", "100%"]

# ---- 0. evidence: HyRAM+ has no default frequencies for blends --------------
print(f"HyRAM+ {getattr(hyram, '__version__', '6.1')}\n")
print("0) Asking HyRAM+ for default leak frequencies of a 20 % H2 blend:")
try:
    get_default_leak_frequencies({"h2": 0.2, "ch4": 0.8})
    print("   (no error - unexpected)")
except TypeError as err:
    print(f"   HyRAM+ answers: TypeError: {err}")

# ---- 1-2. full library table ------------------------------------------------
lib = {sp: get_leak_frequency_set_for_species(sp) for sp in ("ch4", "h2")}
# HyRAM+ stores mu = 999 where a library has no data (placeholder): skip those.
valid = [c for c in lib["ch4"]
         if (lib["ch4"][c][:, 0] < 100).all() and (lib["h2"][c][:, 0] < 100).all()]
skipped = [c for c in lib["ch4"] if c not in valid]
print(f"\n   Components with data in both libraries: {', '.join(valid)}")
print(f"   Skipped (placeholder mu = 999 in at least one library): {', '.join(skipped)}")
rows = []
for c in valid:
    for i, size in enumerate(SIZES):
        r = {"component": c, "leak_size_pct": size}
        for sp in ("ch4", "h2"):
            mu, sg = lib[sp][c][i]
            r[f"mu_{sp}"], r[f"sigma_{sp}"] = mu, sg
            r[f"median_{sp}"] = np.exp(mu)
            r[f"mean_{sp}"] = np.exp(mu + sg ** 2 / 2)
        r["ratio_median_ch4_h2"] = r["median_ch4"] / r["median_h2"]
        rows.append(r)
full = pd.DataFrame(rows)
full.to_csv(OUT / "nivel1_libreria_completa.csv", index=False, float_format="%.6g")

st = full[full.component.isin(COMPONENTS)].copy()
print("\n1) Median annual leak frequency per component (per metre for pipe):")
show = st.pivot(index="component", columns="leak_size_pct", values="ratio_median_ch4_h2")
show.columns = SIZE_LABEL
print("   Ratio CH4 / H2 (how many times more often a CH4 component leaks):")
print(show.round(1).to_string())

# ---- 3. Laura's station -----------------------------------------------------
st["count"] = st.component.map(COMPONENTS)
for sp in ("ch4", "h2"):
    st[f"station_{sp}"] = st["count"] * st[f"median_{sp}"]
st[["component", "count", "leak_size_pct", "median_ch4", "median_h2",
    "station_ch4", "station_h2"]].to_csv(OUT / "nivel1_estacion_laura.csv",
                                         index=False, float_format="%.6g")

by_size = st.groupby("leak_size_pct")[["station_ch4", "station_h2"]].sum()
by_size["ratio"] = by_size.station_ch4 / by_size.station_h2

# cross-check with the component set HyRAM+ builds itself
for sp in ("ch4", "h2"):
    cs = comp.create_component_set(list(COMPONENTS), list(COMPONENTS.values()), species=sp)
    hy = [sum(comp.get_leak_frequencies_at_size_for_set(cs, s).values()) for s in SIZES]
    assert np.allclose(hy, by_size[f"station_{sp}"].values, rtol=1e-12), sp
print("\n2) Laura's station: expected leaks per year (check vs HyRAM+ internal sum: OK)")
tab = by_size.copy()
tab.index = SIZE_LABEL
tab.loc["TOTAL"] = [by_size.station_ch4.sum(), by_size.station_h2.sum(),
                    by_size.station_ch4.sum() / by_size.station_h2.sum()]
print(tab.rename(columns={"station_ch4": "CH4 library", "station_h2": "H2 library",
                          "ratio": "CH4/H2"}).to_string(float_format="%.3g"))
tot_ch4, tot_h2 = by_size.station_ch4.sum(), by_size.station_h2.sum()
print(f"\n   CH4 library: about {tot_ch4:.0f} leaks per year (most of them tiny, 0.01 %)"
      f"   |   H2 library: one leak every {1/tot_h2:.1f} years")

share = st.groupby("component")[["station_ch4", "station_h2"]].sum()
share = 100 * share / share.sum()
print("\n3) Which components produce the leaks (% of station total):")
print(share.rename(columns={"station_ch4": "CH4 %", "station_h2": "H2 %"})
      .round(1).sort_values("CH4 %", ascending=False).to_string())

# ---- figure -----------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
comps = list(COMPONENTS)
xpos = np.arange(len(comps))
d = st[st.leak_size_pct == 1.0].set_index("component").loc[comps]
ax[0].bar(xpos - 0.2, d.median_ch4, 0.4, label="CH$_4$ library")
ax[0].bar(xpos + 0.2, d.median_h2, 0.4, label="H$_2$ library")
ax[0].set_yscale("log")
ax[0].set_xticks(xpos, [f"{c}\n(per m)" if c == "pipe" else c for c in comps])
ax[0].set_ylabel("Median leak frequency (1/yr)")
ax[0].set_title("Per component, 1 % leak size")
for x, r in zip(xpos, d.ratio_median_ch4_h2):
    ax[0].text(x, d.median_ch4.max() * 3, f"×{r:,.0f}", ha="center", fontsize=8)
ax[0].set_ylim(top=d.median_ch4.max() * 300)
ax[0].legend(frameon=False, loc="upper center", ncol=2)

x2 = np.arange(len(SIZES))
ax[1].bar(x2 - 0.2, by_size.station_ch4, 0.4, label="CH$_4$ library")
ax[1].bar(x2 + 0.2, by_size.station_h2, 0.4, label="H$_2$ library")
ax[1].set_yscale("log")
ax[1].set_xticks(x2, SIZE_LABEL)
ax[1].set_xlabel("Leak size (% of pipe flow area)")
ax[1].set_ylabel("Expected leaks per year")
ax[1].set_title("Laura's station (10 valves, 19 joints, 404 m pipe, ...)")
ax[1].legend(frameon=False)
fig.tight_layout()
fig.savefig(OUT / "nivel1_librerias.png", dpi=150)
print(f"\nSaved in {OUT}: nivel1_libreria_completa.csv, nivel1_estacion_laura.csv, "
      "nivel1_librerias.png")
