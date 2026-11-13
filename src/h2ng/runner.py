"""
runner.py - executes one scenario through the HyRAM+ 6.1 physics API and
returns ONE tidy record (dict) with inputs, outputs, status and runtime.
Outputs are converted by parse.py; batches are written by store.py.

A scenario is a plain dict, e.g.
    {"scenario_id": "S0001", "fuel": {"H2": 0.2, "CH4": 0.8},
     "rel_pres_pa": 1e6, "rel_temp_k": 288, "amb_temp_k": 303.15,
     "amb_pres_pa": 101325, "leak_diam_m": 0.02, "rel_angle_deg": 0,
     "dis_coeff": 1.0, "nozzle": "yuce", "rel_humid": 0.89, "bst_mach": 0.35}

Errors are isolated: a failing scenario returns status="error" with the
message, and the batch keeps going.
"""
from __future__ import annotations

import math
import platform
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np

warnings.filterwarnings("ignore")

from .parse import (HEAT_FLUX_THRESHOLDS_KW, plume_fields, jetfire_fields,
                    overpressure_fields, fuel_label as _fuel_label)

# Single receptor set for ALL hazards (correction #2 of the Phase 2 plan).
# Height 1.5 m (API only: the GUI accepts integer positions, see DECISIONS D5).
RECEPTORS_X = [5, 10, 20, 30, 50, 100]
RECEPTOR_Y = 1.5
FLUX_GRID_X = np.round(np.geomspace(0.5, 300, 160), 3)   # m, dense axial grid


def _fluids(sc):
    import hyram.phys.api as api
    amb = api.create_fluid("AIR", sc["amb_temp_k"], sc["amb_pres_pa"])
    rel = api.create_fluid(sc["fuel"], sc["rel_temp_k"], sc["rel_pres_pa"])
    return api, amb, rel


def _plume(api, amb, rel, sc, ang, rec, flux_distances):
    plume = api.analyze_jet_plume(
        amb, rel, sc["leak_diam_m"], rel_angle=ang, dis_coeff=sc["dis_coeff"],
        nozzle_model=sc["nozzle"], create_plot=False)
    rec.update(plume_fields(plume))


def _jetfire(api, amb, rel, sc, ang, rec, flux_distances):
    xs = list(RECEPTORS_X) + (list(FLUX_GRID_X) if flux_distances else [])
    jf = api.jet_flame_analysis(
        amb, rel, sc["leak_diam_m"], dis_coeff=sc["dis_coeff"], rel_angle=ang,
        nozzle_key=sc["nozzle"], rel_humid=sc["rel_humid"], create_temp_plot=False,
        create_flux_plot=False, flux_coordinates=[[x, RECEPTOR_Y, 0] for x in xs])
    rec.update(jetfire_fields(jf, RECEPTORS_X, FLUX_GRID_X if flux_distances else None))


def _overpressure(api, amb, rel, sc, ang, rec, flux_distances):
    op = api.compute_overpressure(
        "bst", [[x, RECEPTOR_Y, 0] for x in RECEPTORS_X], amb, rel, sc["leak_diam_m"],
        release_angle=ang, discharge_coefficient=sc["dis_coeff"],
        nozzle_model=sc["nozzle"], bst_flame_speed=sc["bst_mach"],
        create_overpressure_plot=False, create_impulse_plot=False)
    rec.update(overpressure_fields(op, RECEPTORS_X))


HAZARDS = {"plume": _plume, "jetfire": _jetfire, "overpressure": _overpressure}


def run_physics(sc: dict, flux_distances: bool = True) -> dict:
    """Plume + jet flame + BST overpressure for one scenario.
    Each hazard is isolated: if one model fails, the others are still stored.
    status = ok | partial | error ; errors listed per hazard."""
    rec = {k: v for k, v in sc.items() if k != "fuel"}
    fuel = sc["fuel"]
    rec["x_h2"] = float(fuel.get("H2", 0.0)) if isinstance(fuel, dict) else float(fuel == "H2")
    rec["fuel_label"] = _fuel_label(fuel)
    t0 = time.perf_counter()
    errors = {}
    try:
        api, amb, rel = _fluids(sc)
        ang = math.radians(sc["rel_angle_deg"])
        for name, fn in HAZARDS.items():
            try:
                fn(api, amb, rel, sc, ang, rec, flux_distances)
            except Exception as exc:
                errors[name] = f"{type(exc).__name__}: {exc}"
    except Exception as exc:          # fluid could not even be created
        errors = {h: f"{type(exc).__name__}: {exc}" for h in HAZARDS}
    rec["status"] = "ok" if not errors else ("error" if len(errors) == len(HAZARDS) else "partial")
    rec["error"] = "; ".join(f"{k}: {v}" for k, v in errors.items())
    rec["runtime_s"] = round(time.perf_counter() - t0, 3)
    return rec


def environment_info() -> dict:
    import hyram, scipy, CoolProp
    return {"python": platform.python_version(), "hyram": getattr(hyram, "__version__", "?"),
            "scipy": scipy.__version__, "coolprop": CoolProp.__version__,
            "numpy": np.__version__, "machine": platform.platform()}


def run_batch(scenarios: list[dict], workers: int = 1, flux_distances: bool = True) -> list[dict]:
    """Run many scenarios; parallel when workers > 1."""
    if workers <= 1:
        return [run_physics(s, flux_distances) for s in scenarios]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(run_physics, scenarios, [flux_distances] * len(scenarios)))
