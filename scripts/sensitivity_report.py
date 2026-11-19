"""
WEEK 6 (SO3) - Sensitivity ranking from the latest OAT batches.

Reads the newest runs/*oat+fact*/results.csv (physics) and runs/*qra_oat*/results.csv (AIR),
computes % change and normalized sensitivity index per input, and writes
    results/sensitivity/effects.csv   one row per (input, level, output)
    results/sensitivity/ranking.csv   rank of each input per output (1 = most influential)
    figures/w6/tornado4_{es,en}.png   tornado: LFL reach, 4.7 kW/m2, overpressure 10 m, AIR

    python scripts/sensitivity_report.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from h2ng.scenarios import load_spec, _num
from h2ng.sensitivity import oat_effects, ranking

PHYS_INPUTS = ["x_h2", "rel_pres_pa", "leak_diam_m", "rel_angle_deg", "amb_temp_k", "rel_temp_k", "dis_coeff"]
QRA_INPUTS = ["x_h2", "rel_pres_pa", "rel_angle_deg", "amb_temp_k", "rel_temp_k", "dis_coeff"]
MAX = {"x_h2": 0.20}

LBL = {"es": {"x_h2": "% H₂ (0–20 %)", "rel_pres_pa": "Presión", "leak_diam_m": "Diámetro de fuga",
              "rel_angle_deg": "Ángulo de fuga", "amb_temp_k": "T ambiente", "rel_temp_k": "T del gas",
              "dis_coeff": "Coef. de descarga",
              "lfl_streamline_m": "Alcance LFL", "dist_4.7kw_m": "Distancia a 4.7 kW/m²",
              "overp_10m_kpa": "Sobrepresión a 10 m", "air": "Riesgo individual (AIR)",
              "x": "Cambio respecto al caso base (%)", "na": "no aplica al QRA"},
       "en": {"x_h2": "H₂ % (0–20 %)", "rel_pres_pa": "Pressure", "leak_diam_m": "Leak diameter",
              "rel_angle_deg": "Release angle", "amb_temp_k": "Ambient T", "rel_temp_k": "Gas T",
              "dis_coeff": "Discharge coeff.",
              "lfl_streamline_m": "LFL reach", "dist_4.7kw_m": "Distance to 4.7 kW/m²",
              "overp_10m_kpa": "Overpressure at 10 m", "air": "Individual risk (AIR)",
              "x": "Change from base case (%)", "na": "not a QRA input"}}


def latest(pattern):
    runs = sorted((ROOT / "runs").glob(pattern))
    if not runs:
        raise SystemExit(f"no batch matching runs/{pattern}")
    return runs[-1] / "results.csv"


def main():
    spec = load_spec(ROOT / "spec" / "scenarios.yaml")
    base = {k: _num(v["baseline"]) for k, v in spec["variables"].items()}
    phys = pd.read_csv(latest("*oat+fact*"))
    qra = pd.read_csv(latest("*qra_oat*"))
    phys = phys[phys["status"] != "error"]
    qra = qra[qra["status"] == "ok"]
    eff = pd.concat([
        oat_effects(phys, PHYS_INPUTS, base, ["lfl_streamline_m", "dist_4.7kw_m", "overp_10m_kpa"], MAX),
        oat_effects(qra, QRA_INPUTS, base, ["air"], MAX)], ignore_index=True)
    rk = ranking(eff)
    out = ROOT / "results" / "sensitivity"
    out.mkdir(parents=True, exist_ok=True)
    eff.to_csv(out / "effects.csv", index=False)
    rk.to_csv(out / "ranking.csv", index=False)
    print(rk.to_string(index=False, float_format=lambda v: f"{v:8.1f}"))

    fig_dir = ROOT / "figures" / "w6"
    fig_dir.mkdir(parents=True, exist_ok=True)
    outputs = ["lfl_streamline_m", "dist_4.7kw_m", "overp_10m_kpa", "air"]
    order = (rk[rk.output == "lfl_streamline_m"].sort_values("rank")["input"].tolist())
    for lang in ("es", "en"):
        L = LBL[lang]
        fig, axes = plt.subplots(1, 4, figsize=(13, 3.6), sharey=True)
        for ax, o in zip(axes, outputs):
            t = rk[rk.output == o].set_index("input")
            for i, k in enumerate(order[::-1]):
                if k not in t.index:
                    ax.text(0, i, L["na"], ha="center", va="center", fontsize=7.5, color="#767171", style="italic")
                    continue
                lo, hi = min(t.loc[k, "pct_min"], 0), max(t.loc[k, "pct_max"], 0)
                ax.barh(i, lo, color="#2A78D6", height=0.6)
                ax.barh(i, hi, color="#E07B24", height=0.6)
                a, b = t.loc[k, "pct_min"], t.loc[k, "pct_max"]
                pad = 3
                if a < 0 < b:
                    ax.text(lo - pad, i, f"{a:+.0f} %", va="center", ha="right", fontsize=7)
                    ax.text(hi + pad, i, f"{b:+.0f} %", va="center", fontsize=7)
                elif b <= 0:      # both levels lower the output
                    ax.text(lo - pad, i, f"{a:+.0f} … {b:+.0f} %", va="center", ha="right", fontsize=7)
                else:             # both levels raise it
                    ax.text(hi + pad, i, f"{a:+.0f} … {b:+.0f} %", va="center", fontsize=7)
            ax.axvline(0, color="#404040", lw=0.8)
            ax.set_title(L[o], fontsize=10, color="#5E9B25", fontweight="bold")
            ax.set_xlabel(L["x"], fontsize=8)
            ax.tick_params(labelsize=8)
            ax.spines[["top", "right"]].set_visible(False)
            lim = max(60, t[["pct_min", "pct_max"]].abs().max().max() * 1.6) if len(t) else 60
            ax.set_xlim(-lim if (t["pct_min"] < 0).any() else -lim * 0.35, lim)
        axes[0].set_yticks(range(len(order)))
        axes[0].set_yticklabels([L[k] for k in order[::-1]])
        fig.tight_layout()
        fig.savefig(fig_dir / f"tornado4_{lang}.png", dpi=200)
        plt.close(fig)
    print("wrote", out / "ranking.csv", "and figures/w6/tornado4_{es,en}.png")


if __name__ == "__main__":
    main()
