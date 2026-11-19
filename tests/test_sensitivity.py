"""SO3: checks of the sensitivity index on a synthetic table with a known answer."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from h2ng.sensitivity import oat_effects, ranking

BASE = {"a": 2.0, "b": 10.0, "c": 0.0}


def table():
    # y = a**2 * b**0.5 (+ c): elasticity of y wrt a is 2 near the base, wrt b is 0.5
    rows = []
    for a, b, c in [(2, 10, 0), (2.02, 10, 0), (1.98, 10, 0), (2, 10.1, 0), (2, 9.9, 0), (2, 10, 1)]:
        rows.append(dict(a=a, b=b, c=c, y=a ** 2 * b ** 0.5 + c))
    return pd.DataFrame(rows)


def test_elasticity_matches_exponents():
    e = oat_effects(table(), ["a", "b", "c"], BASE, ["y"])
    sa = e[e.input == "a"]["s_index"].mean()
    sb = e[e.input == "b"]["s_index"].mean()
    assert sa == pytest.approx(2.0, rel=0.02)
    assert sb == pytest.approx(0.5, rel=0.02)


def test_zero_baseline_gives_nan_index_but_pct_change():
    e = oat_effects(table(), ["a", "b", "c"], BASE, ["y"])
    r = e[e.input == "c"].iloc[0]
    assert pd.isna(r["s_index"])
    y0 = 4 * 10 ** 0.5
    assert r["pct_change"] == pytest.approx(100 / y0, rel=1e-9)


def test_ranking_orders_by_largest_change():
    rk = ranking(oat_effects(table(), ["a", "b", "c"], BASE, ["y"]))
    assert rk.sort_values("rank")["input"].tolist()[0] == "c"   # +7.9 % beats +2 % and +0.5 %


def test_max_level_filter():
    e = oat_effects(table(), ["a", "b", "c"], BASE, ["y"], max_level={"a": 2.0})
    assert (e[e.input == "a"]["level"] <= 2.0).all()
