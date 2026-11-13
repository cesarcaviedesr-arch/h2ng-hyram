"""
scenarios.py - reads spec/scenarios.yaml and builds scenario matrices
(one-at-a-time and full-factorial) with unique, reproducible identifiers.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

import yaml

FIXED_KEYS = ["nozzle", "rel_humid", "bst_mach", "amb_pres_pa"]


def load_spec(path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _base(spec) -> dict:
    sc = {k: spec["fixed"][k]["value"] for k in FIXED_KEYS}
    for name, var in spec["variables"].items():
        sc[name] = var["baseline"]
    return sc


def _num(v):
    """YAML 1.1 reads '1.0e6' as a string -> force numbers to float."""
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            return v
    return v


def _finalize(sc: dict, design: str) -> dict:
    sc = {k: _num(v) for k, v in sc.items()}
    x = float(sc["x_h2"])
    sc["fuel"] = "CH4" if x == 0 else "H2" if x == 1 else {"H2": x, "CH4": round(1 - x, 6)}
    payload = json.dumps({k: v for k, v in sc.items() if k != "fuel"}, sort_keys=True)
    sc["scenario_id"] = "S-" + hashlib.sha1(payload.encode()).hexdigest()[:8]
    sc["design"] = design
    return sc


def one_at_a_time(spec, variables=None) -> list[dict]:
    """Each variable over its levels, all others at baseline (baseline kept once)."""
    base = _base(spec)
    out, seen = [], set()
    for name, var in spec["variables"].items():
        if variables and name not in variables:
            continue
        for lvl in var["levels"]:
            sc = _finalize({**base, name: lvl}, design=f"oat:{name}")
            if sc["scenario_id"] in seen:
                continue
            seen.add(sc["scenario_id"])
            sc["varied"] = name
            out.append(sc)
    return out


def full_factorial(spec, variables: list[str]) -> list[dict]:
    base = _base(spec)
    levels = [spec["variables"][v]["levels"] for v in variables]
    return [_finalize({**base, **dict(zip(variables, combo))}, design="factorial")
            for combo in itertools.product(*levels)]
