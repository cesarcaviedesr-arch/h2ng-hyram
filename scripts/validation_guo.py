"""SO1, second verification layer: a published validation case (Guo et al. 2023, PSEP 173).
Case M-8 (Lowesmith & Hankinson 2012): large horizontal natural-gas jet fires at Spadeadam,
orifices of 20, 35 and 50 mm at ~59-62 bara. Compares the HyRAM+ 6.1 mass flow rate with the
measured value and with the HyRAM+ 4.1 value reported by Guo (Table 7).

OPEN: gas temperature and discharge coefficient of M-8 are not given in Guo; they must be
read from Lowesmith & Hankinson (2012). Here Cd = 1 and 0.85 and T = 288/295 K bracket them.
Next: heat flux vs distance (Guo Fig. 15c) once the radiometer positions are available.

    python scripts/validation_guo.py
"""
import warnings
warnings.filterwarnings("ignore")
import hyram.phys.api as api

CASES = [  # test, orifice (m), pressure (Pa abs), measured kg/s, Guo HyRAM+ 4.1 kg/s
    ("M-8-1", 0.020, 59.4e5, 2.9, 3.22),
    ("M-8-2", 0.035, 61.5e5, 9.6, 10.26),
    ("M-8-3", 0.050, 58.8e5, 19.5, 19.94),
]
amb = api.create_fluid("AIR", 288.15, 101325)
print(f"{'Test':<7}{'T (K)':>7}{'Cd':>6}{'HyRAM+ 6.1':>12}{'Measured':>10}{'Guo 4.1':>9}{'Err vs meas.':>14}")
for test, d, p, meas, guo in CASES:
    for t in (288.15, 295.0):
        for cd in (1.0, 0.85):
            gas = api.create_fluid("CH4", t, p)
            m = float(api.analyze_jet_plume(amb, gas, d, rel_angle=0, dis_coeff=cd,
                                            nozzle_model="yuce", create_plot=False)["mass_flow_rate"])
            print(f"{test:<7}{t:>7.1f}{cd:>6.2f}{m:>12.2f}{meas:>10.2f}{guo:>9.2f}{100*(m-meas)/meas:>13.1f}%")
