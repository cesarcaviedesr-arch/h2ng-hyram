"""Fisica de la Fase 1 (Laura Florez): H2 puro en verano, los 3 modulos fisicos de HyRAM+ 6.1.
Mismas entradas que en la GUI (Shared State, Plume Dispersion, Jet Flame, Unconfined Overpressure)
y comparacion con los valores de la tesis (Apendices A, B y C).
Uso:  python scripts\\fisica_laura.py
"""
import warnings
warnings.filterwarnings("ignore")
import hyram.phys.api as api

# 1) Shared State: aire ambiente (verano 30 C) y gas en la tuberia (H2, 1 MPa, 288 K)
aire = api.create_fluid("AIR", 303.15, 101325)
gas = api.create_fluid("H2", 288, 1e6)
fuga = 0.020                                   # diametro de fuga: 20 mm

def fila(nombre, mio, laura, unidad):
    dif = 100 * (mio - laura) / laura
    print(f"{nombre:<34}{mio:>12.4g}{laura:>12.4g}  {unidad:<7}{dif:+6.2f} %")

print(f"{'Resultado':<34}{'Python':>12}{'Laura':>12}  {'Unidad':<7}{'Dif.':>7}")

# 2) Plume Dispersion: nube sin encender, alcance del LFL (4 % H2)
p = api.analyze_jet_plume(aire, gas, fuga, rel_angle=0, dis_coeff=1, nozzle_model="yuce", create_plot=False)
fila("Caudal masico", p["mass_flow_rate"], 0.1978, "kg/s")
fila("Plume: alcance de la nube (LFL)", p["streamline_dists"][0], 16.12, "m")

# 3) Jet Flame: llama por ignicion inmediata, calor en receptores a 2 m de altura
receptores = [[5, 2, 0], [10, 2, 0], [20, 2, 0]]
jf = api.jet_flame_analysis(aire, gas, fuga, dis_coeff=1, rel_angle=0, nozzle_key="yuce", rel_humid=0.89,
                            create_temp_plot=False, create_flux_plot=False, flux_coordinates=receptores)
fila("Jet Flame: largo de la llama", jf[5], 8.70, "m")
for (x, _, _), q, ref in zip(receptores, jf[2], [2.381e4, 6.609e3, 5.350e2]):
    fila(f"Jet Flame: calor a {x} m", q, ref, "W/m2")

# 4) Unconfined Overpressure: explosion por ignicion retardada (BST, Mach 0.35)
op = api.compute_overpressure("bst", [[10, 2, 0], [30, 2, 2], [50, 2, 5]], aire, gas, fuga,
                              bst_flame_speed=0.35, create_overpressure_plot=False, create_impulse_plot=False)
fila("Overpressure: masa inflamable", op["flam_or_det_mass"], 0.0583, "kg")
for x, pr, ref in zip([10, 30, 50], op["overpressures"], [5354, 1678, 1017]):
    fila(f"Overpressure: presion a {x} m", pr, ref, "Pa")
fila("Overpressure: impulso a 10 m", op["impulses"][0], 23.76, "Pa*s")
