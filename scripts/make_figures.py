"""Figures for the weekly meeting (weeks 1-5). Reads only script outputs."""
import glob
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

# Reference categorical palette (fixed order) + text tokens
S = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def fig_parity():
    d = pd.read_csv(ROOT / "results/phase1/comparison.csv").dropna(subset=["gui"])
    fig, ax = plt.subplots(figsize=(5.6, 5.0))
    q = [("heat_flux", "Heat flux (kW/m²)"), ("overpressure", "Overpressure (kPa)"),
         ("impulse", "Impulse (kPa·s)"), ("flammable_mass", "Flammable mass (kg)"),
         ("lfl_streamline", "LFL distance (m)")]
    for i, (k, lab) in enumerate(q):
        s = d[d.quantity == k]
        ax.scatter(s.gui, s.api, s=36, color=S[i], edgecolor="white", linewidth=1.2,
                   label=f"{lab}  n={len(s)}", zorder=3)
    lim = [d[["gui", "api"]].min().min() / 2, d[["gui", "api"]].max().max() * 2]
    ax.plot(lim, lim, color=INK2, lw=1, zorder=2)
    ax.set(xscale="log", yscale="log", xlim=lim, ylim=lim,
           xlabel="Phase 1 — HyRAM+ GUI", ylabel="Phase 2 — HyRAM+ Python API")
    ax.legend(loc="upper left", fontsize=9)
    fig.savefig(FIG / "fig1_parity.png")
    plt.close(fig)


def latest_run():
    runs = sorted(glob.glob(str(ROOT / "runs/*/results.csv")))
    return pd.read_csv(runs[-1]) if runs else None


BASE = dict(leak_diam_m=0.02, rel_pres_pa=1e6, rel_angle_deg=0, amb_temp_k=288.15,
            rel_temp_k=288, dis_coeff=1.0)


def at_base(r, free):
    m = r.status != "error"
    for k, v in BASE.items():
        if k not in free:
            m &= np.isclose(r[k], v)
    return r[m]


def fig_h2_fraction(r):
    base = at_base(r, ["x_h2"]).drop_duplicates("x_h2").sort_values("x_h2")
    blend = base[base.x_h2 <= 0.5]
    pure_h2 = base[base.x_h2 == 1.0].iloc[0]
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    series = [("lfl_streamline_m", "LFL reach — unignited plume"),
              ("dist_4.7kw_m", "Distance to 4.7 kW/m² — jet fire"),
              ("flame_length_m", "Visible flame length")]
    for i, (c, lab) in enumerate(series):
        ax.plot(100 * blend.x_h2, blend[c], color=S[i], lw=2, marker="o", ms=6,
                markeredgecolor="white", label=lab, zorder=3)
        ok = blend[c].dropna()
        last = blend.loc[ok.index[-1]]
        ax.annotate(f"{blend[c].iloc[0]:.1f} → {last[c]:.1f} m",
                    (100 * last.x_h2, last[c]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK2)
    ax.axvspan(-1, 20, color="#f1f0ec", zorder=0)
    ax.text(10, 4.3, "Canadian blending range", ha="center", fontsize=9, color=INK2)
    ax.scatter([50, 50], [7.2, 7.2], s=0)
    ax.annotate("jet-flame solver\nfails at 50 % H₂", (50, 13.3), ha="center",
                fontsize=9, color=INK2)
    ax.set(xlabel="H₂ in blend (mol %)", ylabel="Distance (m)", xlim=(-1, 62), ylim=(4, 17.5))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, fontsize=9)
    ax.set_title(f"Pure H₂ (ref.): LFL {pure_h2.lfl_streamline_m:.1f} m · "
                 f"4.7 kW/m² {pure_h2['dist_4.7kw_m']:.1f} m · flame {pure_h2.flame_length_m:.1f} m",
                 fontsize=9, color=INK2, loc="left")
    fig.savefig(FIG / "fig2_h2_fraction.png")
    plt.close(fig)
    return base


def fig_leak_size(r):
    f = at_base(r, ["x_h2", "leak_diam_m"])
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0), sharex=True)
    for i, x in enumerate([0, 0.2, 1.0]):
        s = f[np.isclose(f.x_h2, x)].drop_duplicates("leak_diam_m").sort_values("leak_diam_m")
        lab = {0: "CH₄", 0.2: "B2 (20 % H₂)", 1.0: "H₂"}[x]
        for a, c in zip(axes, ["lfl_streamline_m", "dist_4.7kw_m"]):
            a.plot(1e3 * s.leak_diam_m, s[c], color=S[i], lw=2, marker="o", ms=6,
                   markeredgecolor="white", label=lab)
    axes[0].set(xlabel="Leak diameter (mm)", ylabel="Distance (m)", title="LFL reach (log–log)",
                xscale="log", yscale="log")
    axes[1].set(xlabel="Leak diameter (mm)", title="Distance to 4.7 kW/m²", xscale="log")
    for a in axes:
        a.set_xticks([1, 5, 10, 20, 52.5])
        a.set_xticklabels(["1", "5", "10", "20", "52.5"])
    axes[0].legend(loc="upper left", fontsize=9)
    fig.savefig(FIG / "fig3_leak_size.png")
    plt.close(fig)


def fig_qra():
    """AIR of the four Phase 1 fuels with ONE component set and Laura's QRA
    configuration (results/qra/qra_4fuels.csv), for both frequency sets."""
    p = ROOT / "results/qra/qra_4fuels.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    d = d[d.status == "ok"]
    fuels = ["CH4", "B1", "B2", "H2"]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), sharey=True)
    for ax, (fs, title) in zip(axes, [("ch4", "CH₄ default leak frequencies"),
                                      ("h2", "H₂ default leak frequencies")]):
        w = 0.38
        for j, (season, col) in enumerate([("summer", S[1]), ("winter", S[0])]):
            v = [d[(d.fuel == f) & (d.season == season) & (d.freq_set == fs)].air.iloc[0] for f in fuels]
            bars = ax.bar(np.arange(4) + (j - 0.5) * w, v, width=w - 0.03, color=col, label=season.capitalize())
            for b_, val in zip(bars, v):
                ax.text(b_.get_x() + b_.get_width() / 2, val * 1.4, f"{val:.1e}", ha="center", fontsize=7, color=INK2, rotation=90)
        ax.axhline(1e-6, color=INK2, lw=1, ls="--")
        ax.text(-0.45, 1.4e-6, "10⁻⁶ /yr — broadly acceptable", ha="left", fontsize=8, color=INK2)
        ax.set(yscale="log", ylim=(1e-12, 1e-4), title=title)
        ax.set_xticks(range(4))
        ax.set_xticklabels(["CH₄", "B1 (10 %)", "B2 (20 %)", "H₂"])
    axes[0].set_ylabel("AIR (fatalities / exposure-year)")
    axes[1].legend(loc="upper right", fontsize=9, ncol=2)
    fig.suptitle("Phase 1 QRA configuration (seed 4416226, detection 0.9), one component set", fontsize=10)
    fig.savefig(FIG / "fig4_qra_air.png")
    plt.close(fig)


def fig_runtime(r):
    ok = r[r.status != "error"].copy()
    ok["kind"] = np.where(ok.x_h2.isin([0, 1]), "Pure fuel", "Blend")
    return ok.groupby("kind").runtime_s.describe()[["count", "mean", "min", "max"]]


if __name__ == "__main__":
    fig_parity()
    fig_qra()
    r = latest_run()
    if r is not None:
        print(fig_h2_fraction(r)[["x_h2", "lfl_streamline_m", "dist_4.7kw_m",
                                  "flame_length_m", "flam_mass_kg"]].to_string())
        fig_leak_size(r)
        print(fig_runtime(r))
    print("figures ->", FIG)
