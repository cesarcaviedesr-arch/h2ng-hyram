"""
FREQUENCY LIBRARY - LEVEL 0: ideal-gas description of the H2-CH4 blend.

Purpose (assumption S1): show that the ideal-gas law is accurate enough, in the
pressure/temperature range of spec v1.1, to describe the blend, by comparing it
with GERG-2008 (CoolProp HEOS, Kunz & Wagner 2012) and with the real-gas orifice
flow that HyRAM+ computes.

For each blend (x_h2 = mole fraction = volume fraction, Amagat's law) it computes:
  1. Molar mass          M_mix = x*M_H2 + (1-x)*M_CH4
  2. Mass fraction       w = x*M_H2 / M_mix
  3. Energy fraction     e = w*LHV_H2 / (w*LHV_H2 + (1-w)*LHV_CH4)   (LHV in MJ/kg)
  4. Density             ideal  rho = P*M/(R*T)   vs   GERG-2008 (CoolProp)
                         -> compressibility Z = rho_ideal / rho_GERG
  5. Choked mass flow through the same hole (20 mm, Cd = 1)
                         ideal  m = Cd*A*P*sqrt(g*M/(R*T))*(2/(g+1))^((g+1)/(2(g-1)))
                         vs     HyRAM+ api.compute_mass_flow (real gas)
     and the volume flow at standard conditions (15 C, 1 atm) = m / rho_std.

Nothing in src/, tests/ or HyRAM+ is modified; this script only reads.

    python scripts/freqlib/nivel0_gas_ideal.py
Output: results/freqlib/nivel0_gas_ideal.csv  and  nivel0_gas_ideal.png
"""
import math
from pathlib import Path

import CoolProp
import CoolProp.CoolProp as CP
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from hyram.phys import api

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "freqlib"
OUT.mkdir(parents=True, exist_ok=True)

# ---- constants (sources in comments) ---------------------------------------
R = 8.314462618                  # J/(mol K), CODATA 2018
M = {"H2": 2.01588e-3, "CH4": 16.0428e-3}   # kg/mol (CoolProp values)
LHV = {"H2": 119.96, "CH4": 50.03}          # MJ/kg, lower heating values
CP_NAME = {"H2": "Hydrogen", "CH4": "Methane"}

T_GAS = 288.15                   # K (15 C, inside spec T_gas 278-293 K)
T_STD, P_STD = 288.15, 101325.0  # standard conditions for volume flow
D_HOLE = 0.020                   # m, 20 mm (spec v1.1 baseline leak)
CD = 1.0                         # discharge coefficient (Laura / QRA default)

X_H2 = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 1.0]
PRESSURES = [2.41325e5, 6.51325e5, 1.0e6, 1.2e6]   # Pa abs (spec v1.1 levels)


def fractions(x):
    m_mix = x * M["H2"] + (1 - x) * M["CH4"]
    w = x * M["H2"] / m_mix
    e = w * LHV["H2"] / (w * LHV["H2"] + (1 - w) * LHV["CH4"])
    return m_mix, w, e


def gerg_density(x, T, P):
    """Mass density from CoolProp HEOS (GERG-2008 parameters for CH4-H2)."""
    if x == 0.0:
        return CP.PropsSI("D", "T", T, "P", P, "Methane")
    if x == 1.0:
        return CP.PropsSI("D", "T", T, "P", P, "Hydrogen")
    return CP.PropsSI("D", "T", T, "P", P, f"HEOS::Methane[{1-x}]&Hydrogen[{x}]")


def ideal_gamma(x, T):
    """Ideal-gas heat-capacity ratio of the blend: cp_mix = sum(x_i*cp0_i)."""
    cp = (x * CP.PropsSI("CP0MOLAR", "T", T, "P", 1e5, "Hydrogen")
          + (1 - x) * CP.PropsSI("CP0MOLAR", "T", T, "P", 1e5, "Methane"))
    return cp / (cp - R)


def ideal_choked_flow(x, T, P):
    m_mix, _, _ = fractions(x)
    g = ideal_gamma(x, T)
    area = math.pi * D_HOLE ** 2 / 4
    return CD * area * P * math.sqrt(g * m_mix / (R * T)) * \
        (2 / (g + 1)) ** ((g + 1) / (2 * (g - 1))), g


def hyram_flow(x, T, P):
    species = {"H2": x, "CH4": 1 - x} if 0 < x < 1 else ("H2" if x == 1 else "CH4")
    fluid = api.create_fluid(species, temp=T, pres=P)
    res = api.compute_mass_flow(fluid, D_HOLE, dis_coeff=CD, create_plot=False)
    return float(res["rates"][0])


rows = []
for P in PRESSURES:
    for x in X_H2:
        m_mix, w, e = fractions(x)
        rho_id = P * m_mix / (R * T_GAS)
        rho_gerg = gerg_density(x, T_GAS, P)
        m_id, g = ideal_choked_flow(x, T_GAS, P)
        m_hy = hyram_flow(x, T_GAS, P)
        rho_std = P_STD * m_mix / (R * T_STD)
        rows.append({
            "P_Pa": P, "P_bar_abs": P / 1e5, "x_h2_molar": x,
            "M_mix_g_mol": m_mix * 1e3, "w_h2_mass": w, "e_h2_energy": e,
            "rho_ideal": rho_id, "rho_gerg": rho_gerg,
            "Z_gerg": rho_id / rho_gerg,
            "rho_error_pct": 100 * (rho_id - rho_gerg) / rho_gerg,
            "gamma_ideal": g,
            "mdot_ideal_kg_s": m_id, "mdot_hyram_kg_s": m_hy,
            "mdot_error_pct": 100 * (m_id - m_hy) / m_hy,
            "Qstd_ideal_m3_s": m_id / rho_std,
        })

df = pd.DataFrame(rows)
# flows relative to pure CH4 at the same pressure
for col in ["mdot_hyram_kg_s", "Qstd_ideal_m3_s"]:
    base = df[df.x_h2_molar == 0.0].set_index("P_Pa")[col]
    df[col.split("_")[0] + "_vs_CH4"] = df[col] / df.P_Pa.map(base)
df.to_csv(OUT / "nivel0_gas_ideal.csv", index=False, float_format="%.6g")

# ---- console summary --------------------------------------------------------
print(f"CoolProp {CoolProp.__version__} | T = {T_GAS} K | hole {D_HOLE*1e3:.0f} mm, Cd = {CD}\n")
print("1) What '% H2' means (same at every pressure):")
print(df[df.P_Pa == 1.0e6][["x_h2_molar", "M_mix_g_mol", "w_h2_mass", "e_h2_energy"]]
      .to_string(index=False, float_format="%.4f"))
print("\n2) Ideal gas vs GERG-2008 and vs HyRAM+ (error in %):")
print(df.pivot(index="x_h2_molar", columns="P_bar_abs", values="rho_error_pct")
      .round(2).to_string())
print(f"\n   max |density error| = {df.rho_error_pct.abs().max():.2f} %"
      f"   max |mass-flow error| = {df.mdot_error_pct.abs().max():.2f} %")
print("\n3) Same 20 mm hole at 10 bar, relative to pure CH4:")
print(df[df.P_Pa == 1.0e6][["x_h2_molar", "mdot_vs_CH4", "Qstd_vs_CH4"]]
      .rename(columns={"mdot_vs_CH4": "mass_flow", "Qstd_vs_CH4": "volume_flow"})
      .to_string(index=False, float_format="%.3f"))

# ---- figure -----------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
for P in PRESSURES:
    d = df[df.P_Pa == P]
    ax[0].plot(d.x_h2_molar * 100, d.rho_error_pct, "o-", label=f"{P/1e5:.1f} bar")
ax[0].axhline(0, color="grey", lw=0.8)
ax[0].set_xlabel("H$_2$ in blend (% mol = % vol)")
ax[0].set_ylabel("Density error, ideal vs GERG-2008 (%)")
ax[0].set_title("Ideal-gas error")
ax[0].legend(frameon=False)

d = df[df.P_Pa == 1.0e6]
ax[1].plot(d.x_h2_molar * 100, d.w_h2_mass * 100, "s-", label="mass fraction")
ax[1].plot(d.x_h2_molar * 100, d.e_h2_energy * 100, "^-", label="energy fraction")
ax[1].plot([0, 100], [0, 100], "k--", lw=0.8, label="molar fraction")
ax[1].set_xlabel("H$_2$ in blend (% mol = % vol)")
ax[1].set_ylabel("H$_2$ share (%)")
ax[1].set_title("Same blend, three ways to count H$_2$")
ax[1].legend(frameon=False)
fig.tight_layout()
fig.savefig(OUT / "nivel0_gas_ideal.png", dpi=150)
print(f"\nSaved: {OUT/'nivel0_gas_ideal.csv'}\n       {OUT/'nivel0_gas_ideal.png'}")
