import itertools

import numpy as np
import pandas as pd
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from h2ng.factorial import anova_shares


def _grid(fun):
    rows = [dict(a=a, b=b, c=c, y=fun(a, b, c)) for a, b, c in itertools.product([1, 2, 4], [1, 3, 9], [1, 2])]
    return pd.DataFrame(rows)


def test_purely_multiplicative_has_no_interaction():
    df = _grid(lambda a, b, c: 5 * a ** 2 * b)          # log y additive in log a, log b
    s = anova_shares(df, ["a", "b", "c"], "y").set_index("term")["pct"]
    assert s["c"] == pytest.approx(0, abs=1e-9)
    assert s[["a x b", "a x c", "b x c", "higher order"]].sum() == pytest.approx(0, abs=1e-9)
    assert s["a"] + s["b"] == pytest.approx(100)


def test_interaction_is_detected():
    df = _grid(lambda a, b, c: a ** (1 + np.log10(b)))  # effect of a depends on b
    s = anova_shares(df, ["a", "b", "c"], "y").set_index("term")["pct"]
    assert s["a x b"] > 1.0
    assert s["a x c"] == pytest.approx(0, abs=1e-9)


def test_incomplete_design_rejected():
    df = _grid(lambda a, b, c: a * b).iloc[:-1]
    with pytest.raises(ValueError):
        anova_shares(df, ["a", "b", "c"], "y")
