"""
factorial.py - variance decomposition of a balanced full-factorial design (SO3, step 3).

For each output Y the total sum of squares of y = log10(Y) is split into:
  main effect of each factor, two-factor interactions, and the remainder
  (three-factor and higher interactions).
Working in log10 means effects are multiplicative (a factor that doubles Y
adds log10(2) whatever the other factors are). An interaction share near 0 %
means the factors act independently; a large share means the effect of one
factor depends on the level of another.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd


def anova_shares(df: pd.DataFrame, factors: list[str], output: str,
                 log: bool = True, floor: float | None = None) -> pd.DataFrame:
    """Percent of the total sum of squares explained by each main effect and
    each two-factor interaction. df must hold one row per factorial cell."""
    d = df[factors + [output]].dropna().copy()
    y = d[output].astype(float)
    if log:
        if floor is not None:
            y = y.clip(lower=floor)
        if (y <= 0).any():
            raise ValueError(f"{output}: non-positive values; pass floor=")
        y = np.log10(y)
    d["_y"] = y
    n_cells = int(np.prod([d[f].nunique() for f in factors]))
    if len(d) != n_cells:
        raise ValueError(f"{output}: {len(d)} rows for {n_cells} cells (design not balanced/complete)")
    grand = d["_y"].mean()
    ss_tot = float(((d["_y"] - grand) ** 2).sum())
    rows, main = [], {}
    for f in factors:
        m = d.groupby(f)["_y"].transform("mean")
        main[f] = m
        rows.append(dict(term=f, kind="main", ss=float(((m - grand) ** 2).sum())))
    for a, b in itertools.combinations(factors, 2):
        mab = d.groupby([a, b])["_y"].transform("mean")
        inter = mab - main[a] - main[b] + grand
        rows.append(dict(term=f"{a} x {b}", kind="2-way", ss=float((inter ** 2).sum())))
    out = pd.DataFrame(rows)
    rest = ss_tot - out["ss"].sum()
    out = pd.concat([out, pd.DataFrame([dict(term="higher order", kind="rest", ss=max(rest, 0.0))])])
    out["pct"] = 100 * out["ss"] / ss_tot if ss_tot > 0 else 0.0
    out.insert(0, "output", output)
    return out.reset_index(drop=True)
