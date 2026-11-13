"""
parse.py - converts raw HyRAM+ 6.1 outputs into flat, tidy fields
(one record per scenario). runner.py calls the API; this module only
reads the returned objects, so the field names live in one place.

Fields: mass flow, LFL reach, flame length, radiant fraction, heat flux at
receptors, distances to 1.6 / 4.7 / 25 kW/m2, overpressure, impulse,
flammable mass, and PLL / FAR / AIR for QRA runs.
"""
from __future__ import annotations

import numpy as np

HEAT_FLUX_THRESHOLDS_KW = [1.6, 4.7, 25.0]   # tolerable, pain / 2nd-degree burns, lethal


def plume_fields(plume: dict) -> dict:
    (lfl, ((_, x_max), (y_min, y_max))), = plume["mole_frac_dists"].items()
    return dict(mass_flow_kg_s=float(plume["mass_flow_rate"]), lfl_molfrac=float(lfl),
                lfl_streamline_m=float(plume["streamline_dists"][0]),
                lfl_x_max_m=float(x_max), lfl_y_min_m=float(y_min), lfl_y_max_m=float(y_max))


def flux_distances(x, q_w) -> dict:
    """Largest axial distance where flux >= each threshold (linear interpolation
    beyond the last crossing). If still above at the grid end, the end is reported."""
    x, q_w = np.asarray(x), np.asarray(q_w)
    out = {}
    for thr in HEAT_FLUX_THRESHOLDS_KW:
        t = thr * 1e3
        above = np.where(q_w >= t)[0]
        if len(above) == 0:
            d = 0.0
        elif above[-1] == len(x) - 1:
            d = float(x[-1])
        else:
            i = above[-1]
            d = float(np.interp(t, [q_w[i + 1], q_w[i]], [x[i + 1], x[i]]))
        out[f"dist_{thr:g}kw_m"] = d
    return out


def jetfire_fields(jf, receptors_x, grid_x=None) -> dict:
    """jf = tuple returned by api.jet_flame_analysis; flux evaluated at
    receptors_x first, then (optionally) on grid_x for the threshold distances."""
    flux = np.asarray(jf[2])
    rec = dict(flame_length_m=float(jf[5]), radiant_fraction=float(jf[6]), radiant_power_w=float(jf[4]))
    for x, q in zip(receptors_x, flux[:len(receptors_x)]):
        rec[f"flux_{x}m_kw"] = float(q) / 1e3
    if grid_x is not None:
        rec.update(flux_distances(grid_x, flux[len(receptors_x):]))
    return rec


def overpressure_fields(op: dict, receptors_x) -> dict:
    rec = {"flam_mass_kg": float(op["flam_or_det_mass"])}
    for x, p, i in zip(receptors_x, op["overpressures"], op["impulses"]):
        rec[f"overp_{x}m_kpa"] = float(p) / 1e3
        rec[f"impulse_{x}m_kpas"] = float(i) / 1e3
    return rec


def qra_fields(result: dict) -> dict:
    """result = dict returned by hyram.qra.analysis.conduct_analysis."""
    return dict(pll=float(result["total_pll"]), far=float(result["far"]), air=float(result["air"]))


def fuel_label(fuel) -> str:
    if isinstance(fuel, str):
        return fuel.upper()
    x = fuel.get("H2", 0.0)
    return "CH4" if x == 0 else "H2" if x == 1 else f"H2-{round(100 * x)}%"
