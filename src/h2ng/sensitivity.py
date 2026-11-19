"""
sensitivity.py - SO3 deterministic sensitivity screening (plan section 5.4, steps 1-2).

Input : a tidy one-at-a-time (OAT) table, one row per scenario, with a column
        `varied` (name of the input changed; "baseline" for the base case) and the
        input / output columns produced by runner.py or qra_oat.py.
Output: for every (input, level, output):
        pct_change = 100 * (Y - Y0) / Y0                  relative change of the output
        s_index    = (dY / Y0) / (dX / X0)                normalized sensitivity index
                     (elasticity; NaN when the baseline input X0 is 0, e.g. angle 0 deg)
        and a ranking per output by the largest |pct_change| over the levels
        (the bar length of the tornado chart).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Outputs used for the tornado charts (plan 5.4: LFL reach, 4.7 kW/m2, overpressure at 10 m, AIR)
METRICS = {
    "lfl_streamline_m": "LFL reach (m)",
    "dist_4.7kw_m": "Distance to 4.7 kW/m² (m)",
    "overp_10m_kpa": "Overpressure at 10 m (kPa)",
    "air": "AIR (fatalities/yr)",
}


def baseline_row(df: pd.DataFrame, inputs: list[str], baseline: dict) -> pd.Series:
    """The row whose inputs all equal the baseline values."""
    m = np.ones(len(df), dtype=bool)
    for k in inputs:
        m &= np.isclose(df[k].astype(float), float(baseline[k]))
    if not m.any():
        raise ValueError("baseline scenario not found in the table")
    return df[m].iloc[0]


def oat_effects(df: pd.DataFrame, inputs: list[str], baseline: dict, outputs: list[str],
                max_level: dict | None = None) -> pd.DataFrame:
    """Long table: one row per (input, level, output).
    A row belongs to input k when only k differs from the baseline.
    max_level: optional {input: max value kept}, e.g. {"x_h2": 0.20} to stay inside P1."""
    b = baseline_row(df, inputs, baseline)
    rows = []
    for k in inputs:
        others = [j for j in inputs if j != k]
        m = np.ones(len(df), dtype=bool)
        for j in others:
            m &= np.isclose(df[j].astype(float), float(baseline[j]))
        m &= ~np.isclose(df[k].astype(float), float(baseline[k]))
        if max_level and k in max_level:
            m &= df[k].astype(float) <= max_level[k] + 1e-12
        x0 = float(baseline[k])
        for _, r in df[m].iterrows():
            x = float(r[k])
            for y in outputs:
                if y not in df or pd.isna(r.get(y)) or pd.isna(b.get(y)):
                    continue
                y0, yv = float(b[y]), float(r[y])
                pct = 100 * (yv - y0) / y0 if y0 else np.nan
                s = ((yv - y0) / y0) / ((x - x0) / x0) if (y0 and x0) else np.nan
                rows.append(dict(input=k, level=x, baseline_level=x0, output=y,
                                 value=yv, baseline_value=y0, pct_change=pct, s_index=s))
    return pd.DataFrame(rows)


def ranking(effects: pd.DataFrame) -> pd.DataFrame:
    """Per output: min / max % change over the levels, swing, mean |S|, and rank (1 = most influential)."""
    g = effects.groupby(["output", "input"])
    t = g["pct_change"].agg(pct_min="min", pct_max="max").reset_index()
    t["max_abs_pct"] = np.maximum(t["pct_min"].abs(), t["pct_max"].abs())
    t["mean_abs_s"] = g["s_index"].apply(lambda s: s.abs().mean()).values
    t["rank"] = t.groupby("output")["max_abs_pct"].rank(ascending=False, method="min").astype(int)
    return t.sort_values(["output", "rank"]).reset_index(drop=True)
