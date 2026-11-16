"""
qra.py - HyRAM+ 6.1 QRA with the Phase 1 (Laura Florez) configuration.

Inputs from the thesis, Appendix D (Figs. D-1 to D-7, uncompressed PDF):
  components : 10 valves, 2 instruments, 19 joints, 1 filter, 4 flanges, 404 m pipe
  pipe       : 2 in inner diameter
  refueling  : 0 vehicles (no dispenser failures)
  occupants  : 1 station worker  X~U(1,20)  Y=0 Z~U(1,12)  2000 h/yr
               581 nearby people X~U(1,311) Y=0 Z~U(1,93)  2000 h/yr
  models     : BST Mach 0.35, TNO thermal probit 10 s, head-impact overpressure probit
  detection  : gas detection credit 0.9 (Laura used 0 in H2 winter only, Fig. D-5)
  seed       : 4416226

Occupant positions are drawn exactly like the GUI: numpy default_rng(seed),
per person X then Z (a constant Y draws nothing). With this seed the four
Phase 1 cases are reproduced exactly (tests/test_qra_laura.py).
"""
from __future__ import annotations

import time
import warnings

import numpy as np

warnings.filterwarnings("ignore")

LAURA_SEED = 4416226
COMPONENTS = {"valve": 10, "instrument": 2, "joint": 19, "filter": 1, "flange": 4, "pipe": 404}
PIPE_INNER_DIAM_M = 2 * 0.0254
OCCUPANT_GROUPS = [  # (name, count, x_max, z_max, hours_per_year); X,Z ~ U(1, max), Y = 0
    ("Station workers", 1, 20, 12, 2000),
    ("Nearby people", 581, 311, 93, 2000),
]
QRA_DEFAULTS = dict(
    amb_pres=101325, rel_temp=288, rel_pres=1e6, discharge_coeff=1, detection_credit=0.9,
    overp_method="bst", bst_flame_speed=0.35, probit_thermal_id="tno", exposure_time=10,
    probit_overp_id="head", nozzle_model="yuce", rel_angle=0, rel_humid=0.89,
)


def occupants(seed: int = LAURA_SEED, groups=OCCUPANT_GROUPS):
    """Positions [x, y, z] and exposure hours, drawn like the HyRAM+ GUI."""
    rng = np.random.default_rng(seed)
    locs, hours = [], []
    for _name, n, xmax, zmax, h in groups:
        for _ in range(n):
            x = rng.uniform(1, xmax)
            z = rng.uniform(1, zmax)
            locs.append([x, 0.0, z])
            hours.append(h)
    return locs, hours


def run_qra(fuel, amb_temp_k: float, freq_species: str | None = None,
            seed: int = LAURA_SEED, **overrides) -> dict:
    """One QRA. fuel: 'h2', 'ch4' or {'H2': x, 'CH4': 1-x}.
    freq_species: which HyRAM+ default leak frequencies to use ('h2' or 'ch4'), or
    'joshi' = CH4 values for NG and blends, H2 values for pure H2 (Joshi et al. 2025);
    default = the fuel itself for pure fuels (what the GUI does)."""
    import hyram.qra.analysis as qa
    import hyram.qra.component as comp
    import hyram.qra.component_failure as cf

    if freq_species == "joshi":
        # Joshi et al. (2025): CH4 frequencies for NG and blends, H2 frequencies for pure H2
        freq_species = "h2" if (isinstance(fuel, str) and fuel.lower() in ("h2", "hydrogen")) else "ch4"
    if freq_species is None:
        if not isinstance(fuel, str):
            raise ValueError("blends need freq_species='h2', 'ch4' or 'joshi'")
        freq_species = fuel
    cs = comp.create_component_set(list(COMPONENTS), list(COMPONENTS.values()), species=freq_species)
    locs, hours = occupants(seed)
    kw = {**QRA_DEFAULTS, **overrides}
    t0 = time.perf_counter()
    r = qa.conduct_analysis(
        pipe_inner_diam=PIPE_INNER_DIAM_M, amb_temp=amb_temp_k, rel_species=fuel,
        locations=locs, occupant_hours=hours, component_set=cs,
        failure_set=cf.create_failure_set(num_vehicles=0, daily_fuelings=0, vehicle_days=0),
        create_plots=False, **kw)
    return {"pll": float(r["total_pll"]), "far": float(r["far"]), "air": float(r["air"]),
            "runtime_s": round(time.perf_counter() - t0, 1)}
