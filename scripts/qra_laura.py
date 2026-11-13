"""QRA de Laura (Fase 1), H2 puro en verano: misma configuracion que la GUI de HyRAM+ 6.1.
Fuente de las entradas: tesis de Laura Florez (PDF sin comprimir), Apendice D (Fig. D-1 a D-4).
Con la semilla 4416226 reproduce EXACTO PLL, FAR y AIR de Laura.
Uso:  python scripts\\qra_laura.py            (semilla 4416226, la de Laura)
      python scripts\\qra_laura.py 12345      (otra semilla)
"""
import sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
import hyram.qra.analysis as qa
import hyram.qra.component as comp
import hyram.qra.component_failure as cf

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 4416226

# 1) System Description > Components e Interconnecting Piping (Fig. D-1)
categorias = ["valve", "instrument", "joint", "filter", "flange", "pipe"]
cantidades = [10, 2, 19, 1, 4, 404]          # pipe = metros de tuberia
componentes = comp.create_component_set(categorias, cantidades, species="h2")
diametro_tubo = 2 * 0.0254                   # 2 in -> m

# 2) Refueling Demands = 0 (Fig. D-2): sin fallas de llenado de vehiculos
fallas_llenado = cf.create_failure_set(num_vehicles=0, daily_fuelings=0, vehicle_days=0)

# 3) Occupants (Fig. D-2): mismo sorteo que la GUI (por persona: X y luego Z)
grupos = [  # (cantidad, X max, Z max)   X y Z ~ Uniforme(1, max); Y = 0
    (1, 20, 12),     # Station workers
    (581, 311, 93),  # Nearby people
]
rng = np.random.default_rng(SEED)
posiciones = []
for n, xmax, zmax in grupos:
    for _ in range(n):
        x = rng.uniform(1, xmax)
        z = rng.uniform(1, zmax)
        posiciones.append([x, 0.0, z])
horas = [2000] * len(posiciones)             # horas expuestas / ocupante / ano

# 4) Shared State + Consequence Models (Fig. D-3) y correr el QRA
r = qa.conduct_analysis(
    pipe_inner_diam=diametro_tubo, amb_temp=303.15, amb_pres=101325,
    rel_temp=288, rel_pres=1e6, rel_species="h2",
    locations=posiciones, occupant_hours=horas,
    component_set=componentes, failure_set=fallas_llenado,
    discharge_coeff=1, detection_credit=0.9, nozzle_model="yuce", rel_angle=0,
    overp_method="bst", bst_flame_speed=0.35,
    probit_thermal_id="tno", exposure_time=10, probit_overp_id="head",
    rel_humid=0.89, create_plots=False)

print(f"Semilla: {SEED}   Ocupantes: {len(posiciones)}")
print(f"PLL = {r['total_pll']:.3e} fatalidades/ano")
print(f"FAR = {r['far']:.3e} fatalidades en 1e8 horas-persona")
print(f"AIR = {r['air']:.3e} fatalidades/ano-expuesto")
print("Laura (Fig. D-4):  PLL 5.817e-07 | FAR 1.141e-05 | AIR 2.282e-10")
