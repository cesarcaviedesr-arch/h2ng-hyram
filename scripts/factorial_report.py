"""
WEEK 8 (SO3, step 3) - Interaction analysis of the factorial runs.

Reads the latest runs/*factorial_phys and runs/*factorial_qra folders and writes
  results/factorial/shares.csv            % of the variance of each output explained
                                          by each factor and each pair of factors
  figures/w8/factorial_shares_{es,en}.png bar chart of those shares
  figures/w8/interaction_air_{es,en}.png  AIR vs pressure for each release angle
  figures/w8/interaction_flux_{es,en}.png distance to 4.7 kW/m2 vs leak size per angle

Shares are computed on the outputs themselves (linear scale), so they answer:
"which factor, or pair of factors, explains how much of the variation?"

    python scripts/factorial_report.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from h2ng.factorial import anova_shares

PHYS_F = ["leak_diam_m", "rel_pres_pa", "rel_angle_deg", "x_h2"]
QRA_F = ["rel_pres_pa", "rel_angle_deg", "dis_coeff", "x_h2"]
OUTPUTS = [("phys", "lfl_streamline_m"), ("phys", "dist_4.7kw_m"),
           ("phys", "overp_10m_kpa"), ("qra", "air")]
LAB = {
    "es": {"leak_diam_m": "Fuga", "rel_pres_pa": "Presión", "rel_angle_deg": "Ángulo",
           "x_h2": "% H₂", "dis_coeff": "Cd", "higher order": "Orden superior",
           "lfl_streamline_m": "Distancia al LFL", "dist_4.7kw_m": "Distancia a 4.7 kW/m²",
           "overp_10m_kpa": "Sobrepresión a 10 m", "air": "AIR",
           "title": "Diseño factorial: qué explica la variación de cada resultado",
           "xlab": "% de la variación explicada", "main": "Efectos principales",
           "inter": "Interacciones entre dos factores",
           "air_t": "AIR vs presión según el ángulo de la fuga", "p": "Presión (bar abs)",
           "flux_t": "Distancia a 4.7 kW/m² vs tamaño de fuga", "d": "Diámetro de fuga (mm)",
           "dist": "Distancia (m)", "ang": "Ángulo"},
    "en": {"leak_diam_m": "Leak", "rel_pres_pa": "Pressure", "rel_angle_deg": "Angle",
           "x_h2": "% H₂", "dis_coeff": "Cd", "higher order": "Higher order",
           "lfl_streamline_m": "LFL distance", "dist_4.7kw_m": "Distance to 4.7 kW/m²",
           "overp_10m_kpa": "Overpressure at 10 m", "air": "AIR",
           "title": "Factorial design: what explains the variation of each output",
           "xlab": "% of the variation explained", "main": "Main effects",
           "inter": "Two-factor interactions",
           "air_t": "AIR vs pressure for each release angle", "p": "Pressure (bar abs)",
           "flux_t": "Distance to 4.7 kW/m² vs leak size", "d": "Leak diameter (mm)",
           "dist": "Distance (m)", "ang": "Angle"},
}
COL = {0: "#5E9B25", 45: "#E07B24", 90: "#595959"}


def latest(tag):
    runs = sorted((ROOT / "runs").glob(f"*_{tag}"))
    if not runs:
        sys.exit(f"no runs/*_{tag} folder: run scripts/factorial_w8.py first")
    return pd.read_csv(runs[-1] / "results.csv"), runs[-1].name


def term_label(t, L):
    return " × ".join(L.get(p, p) for p in t.split(" x "))


def main():
    phys, pname = latest("factorial_phys")
    qra, qname = latest("factorial_qra")
    tables = []
    for src, out in OUTPUTS:
        df, fac = (phys, PHYS_F) if src == "phys" else (qra, QRA_F)
        tables.append(anova_shares(df, fac, out, log=False))
    shares = pd.concat(tables, ignore_index=True)
    (ROOT / "results" / "factorial").mkdir(parents=True, exist_ok=True)
    shares.round(3).to_csv(ROOT / "results" / "factorial" / "shares.csv", index=False)
    print(f"sources: {pname}, {qname}\n")
    print(shares.pivot_table(index="term", columns="output", values="pct", sort=False).round(1).to_string())

    figdir = ROOT / "figures" / "w8"
    figdir.mkdir(parents=True, exist_ok=True)
    for lang, L in LAB.items():
        # 1) shares: one panel per output, top-6 terms
        fig, axes = plt.subplots(1, 4, figsize=(17, 4.6), sharex=True)
        for ax, (_, out) in zip(axes, OUTPUTS):
            s = shares[shares.output == out].sort_values("pct", ascending=False).head(6)[::-1]
            colors = ["#5E9B25" if k == "main" else "#E07B24" if k == "2-way" else "#BFBFBF" for k in s.kind]
            ax.barh([term_label(t, L) for t in s.term], s.pct, color=colors)
            for y, v in enumerate(s.pct):
                ax.text(v + 1, y, f"{v:.0f} %", va="center", fontsize=9)
            ax.set_title(L[out], fontsize=11); ax.set_xlim(0, 110); ax.tick_params(labelsize=9)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
        axes[0].set_xlabel(L["xlab"]); fig.suptitle(L["title"], fontsize=12)
        from matplotlib.patches import Patch
        fig.legend(handles=[Patch(color="#5E9B25", label=L["main"]), Patch(color="#E07B24", label=L["inter"])],
                   loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.0))
        fig.tight_layout(rect=(0, 0.09, 1, 1)); fig.savefig(figdir / f"factorial_shares_{lang}.png", dpi=200); plt.close(fig)

        # 2) AIR interaction: pressure x angle (x_h2 = 0.10, Cd = 1)
        fig, ax = plt.subplots(figsize=(6.4, 4.4))
        sub = qra[(qra.x_h2 == 0.10) & (qra.dis_coeff == 1.0)]
        for ang, g in sub.groupby("rel_angle_deg"):
            g = g.sort_values("rel_pres_pa")
            ax.plot(g.rel_pres_pa / 1e5, g.air, "o-", color=COL[ang], lw=2, label=f"{L['ang']} {ang:g}°")
        ax.set_yscale("log"); ax.set_xlabel(L["p"]); ax.set_ylabel("AIR (1/yr)")
        ax.set_title(L["air_t"] + " (10 % H₂, Cd = 1)", fontsize=10); ax.grid(alpha=.3, which="both"); ax.legend()
        fig.tight_layout(); fig.savefig(figdir / f"interaction_air_{lang}.png", dpi=200); plt.close(fig)

        # 3) heat-flux distance interaction: leak x angle (x_h2 = 0.10, 10 bar)
        fig, ax = plt.subplots(figsize=(6.4, 4.4))
        sub = phys[(phys.x_h2 == 0.10) & (phys.rel_pres_pa == 1.0e6)]
        for ang, g in sub.groupby("rel_angle_deg"):
            g = g.sort_values("leak_diam_m")
            ax.plot(g.leak_diam_m * 1e3, g["dist_4.7kw_m"], "o-", color=COL[ang], lw=2, label=f"{L['ang']} {ang:g}°")
        ax.set_xlabel(L["d"]); ax.set_ylabel(L["dist"])
        ax.set_title(L["flux_t"] + " (10 % H₂, 10 bar)", fontsize=10); ax.grid(alpha=.3); ax.legend()
        fig.tight_layout(); fig.savefig(figdir / f"interaction_flux_{lang}.png", dpi=200); plt.close(fig)
    print(f"\nfigures -> {figdir}")


if __name__ == "__main__":
    main()
