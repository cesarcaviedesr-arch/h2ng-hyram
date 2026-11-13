"""
Phase 1 reference values (Laura Flórez, HyRAM+ 6.1 GUI).

Transcribed from the screenshots in the appendices of the Phase 1 thesis:
  - Appendix A: plume dispersion (LFL streamline distance)
  - Appendix B: jet flame (radiative heat flux at 10 receptors)
  - Appendix C: unconfined overpressure / impulse (BST, Mach 0.35)
  - Section 5.4 / Appendix D: QRA (pure H2 and CH4 only)

Units: heat flux W/m2, overpressure Pa, impulse Pa*s, distances m, mass kg.
Values marked None could not be read from the compressed PDF and must be
filled in from the original GUI files.
"""

# Common inputs of all Phase 1 scenarios
COMMON = dict(
    leak_diam_m=0.020,          # 20 mm
    rel_pres_pa=1.0e6,          # 1 MPa absolute
    rel_temp_k=288.0,
    amb_pres_pa=101325.0,       # GUI shows 0.10132 MPa
    dis_coeff=1.0,
    rel_angle_deg=0.0,          # horizontal
    nozzle="yuce",              # Yuceil/Otugen
    rel_humid=0.89,
    bst_mach=0.35,
)

SEASONS = {"summer": 303.15, "winter": 258.15}   # 30 degC / -15 degC

FUELS = {
    "CH4": {"CH4": 1.0},
    "B1":  {"H2": 0.10, "CH4": 0.90},
    "B2":  {"H2": 0.20, "CH4": 0.80},
    "H2":  {"H2": 1.0},
}

# Receptors used in Phase 1 (they differ by hazard; correction #2 of the plan)
FLUX_RECEPTORS = [[5, 2, 0], [10, 2, 0], [20, 2, 0], [31, 2, 0], [31, 2, 2],
                  [45, 2, 0], [45, 2, 5], [60, 2, 0], [75, 2, 0], [100, 2, 0]]
OVERP_RECEPTORS = [[10, 2, 0], [30, 2, 2], [50, 2, 5]]   # GUI accepts integers only: Laura ran y = 2 m (thesis text says 1.5 m)

# ---- Appendix B: radiative heat flux (W/m2) at FLUX_RECEPTORS -------------
HEAT_FLUX = {
    ("H2", "summer"):  [2.381e4, 6.609e3, 5.350e2, 1.643e2, 1.633e2, 6.567e1, 6.456e1, 3.334e1, 1.994e1, 1.038e1],
    ("H2", "winter"):  [2.675e4, 5.380e3, 5.327e2, 1.723e2, 1.712e2, 7.113e1, 7.001e1, 3.693e1, 2.245e1, 1.193e1],
    ("CH4", "summer"): [3.990e4, 2.390e5, 1.996e3, 4.967e2, 4.928e2, 1.832e2, 1.797e2, 8.961e1, 5.251e1, 2.682e1],
    ("CH4", "winter"): [4.978e4, 2.486e5, 1.814e3, 4.973e2, 4.935e2, 1.921e2, 1.887e2, 9.663e1, 5.773e1, 3.020e1],
    ("B1", "summer"):  [3.901e4, 1.801e5, 1.781e3, 4.546e2, 4.510e2, 1.691e2, 1.660e2, 8.307e1, 4.878e1, 2.497e1],
    ("B1", "winter"):  [4.830e4, 2.329e5, 1.637e3, 4.570e2, 4.538e2, 1.778e2, 1.747e2, 8.973e1, 5.371e1, 2.814e1],
    ("B2", "summer"):  [3.804e4, 1.300e5, 1.581e3, 4.140e2, 4.108e2, 1.554e2, 1.526e2, 7.686e1, 4.512e1, 2.314e1],
    ("B2", "winter"):  [4.669e4, 2.014e5, 1.469e3, 4.180e2, 4.151e2, 1.638e2, 1.610e2, 8.295e1, 4.974e1, 2.610e1],
}

# ---- Appendix C: overpressure (Pa) and impulse (Pa*s) at OVERP_RECEPTORS ----
OVERPRESSURE = {
    ("H2", "summer"):  [5354, 1678, 1017], ("H2", "winter"):  [5046, 1572, 1010],
    ("CH4", "summer"): [4643, 1283, 1010], ("CH4", "winter"): [4167, 1180, 1010],
    ("B1", "summer"):  [4714, 1310, 1010], ("B1", "winter"):  [4226, 1208, 1010],
    ("B2", "summer"):  [4775, 1336, 1010], ("B2", "winter"):  [4283, 1237, 1010],
}
IMPULSE = {
    ("H2", "summer"):  [23.76, 7.192, 4.010], ("H2", "winter"):  [20.45, 6.243, 3.639],
    ("CH4", "summer"): [14.06, 3.793, 2.777], ("CH4", "winter"): [11.89, 3.303, 2.597],
    ("B1", "summer"):  [14.55, 3.997, 2.847], ("B1", "winter"):  [12.38, 3.438, 2.663],
    ("B2", "summer"):  [15.02, 4.196, 2.916], ("B2", "winter"):  [12.88, 3.572, 2.729],
}

# ---- Section 5.2 / Fig. 10: flammable mass (kg) ---------------------------
FLAM_MASS = {
    ("H2", "summer"): 0.0583, ("H2", "winter"): 0.0470,
    ("CH4", "summer"): 0.0502, ("CH4", "winter"): 0.0410,
}

# ---- Appendix A: LFL streamline (horizontal) distance (m) -----------------
# Only the legible values; the rest must be read from the original files.
LFL_DIST = {
    ("H2", "summer"): 16.12, ("CH4", "summer"): 5.82, ("CH4", "winter"): 5.20,
    ("B1", "summer"): 6.13, ("B2", "summer"): 6.47,
    # winter values read from the uncompressed thesis PDF (12 Nov 2026)
    ("H2", "winter"): 14.83, ("B1", "winter"): 5.49, ("B2", "winter"): 5.81,
}

# ---- Section 5.4: AIR (fatalities / exposure-year), pure fuels only -------
AIR = {
    ("H2", "summer"): 2.282e-10, ("H2", "winter"): 3.786e-9,  # Fig. D-5 (text says 3.789e-9); NOTE: detection credit 0 in that run
    ("CH4", "summer"): 1.036e-7, ("CH4", "winter"): 1.177e-7,
}
