# Decision log

| # | Date | Decision | Reason |
|---|---|---|---|
| D1 | 2026-10-27 | Pin `hyram==6.1`, `scipy<1.15`; use Python 3.12/3.13 | SciPy ≥1.15 breaks the HyRAM+ 6.1 ODE solver; SciPy 1.14 has no wheels for Python ≥3.14 |
| D2 | 2026-10-27 | Phase 1 GUI values transcribed from thesis appendices into `phase1_reference.py` | Single source of truth for the regression tests |
| D3 | 2026-10-27 | Tolerances: 1 % = Match, 1–5 % = Small diff., >5 % = Mismatch | Plan §5.3 (1 % target) |
| D4 | 2026-10-27 | H2 summer flux at 31 m corrected to 164.3 / 163.3 W/m² (first read as 184.3 / 183.3 from the compressed PDF) | Zoomed screenshot; API value 164.3 confirms |
| D5 | 2026-10-28 | Overpressure receptors of Phase 1 are (10, **2**, 0), (30, **2**, 2), (50, **2**, 5), not y = 1.5 m as the thesis text says. The HyRAM+ GUI only accepts integer positions (confirmed manually by César: y = 1.5 cannot be typed; GUI with y = 1 gives 5501 Pa = API at y = 1). With y = 2 the API matches all 24 overpressure/impulse values within 0.05 % → tolerance back to 1 % | Solves the 1.4–2.6 % 'GUI vs API offset' of 27 oct: it was a receptor-height mismatch, not a model difference |
| D6 | 2026-10-27 | Thesis text values for H2 overpressure at 10 m are inverted (text: 5.05 summer / 5.35 winter; appendix C: 5.354 summer / 5.046 winter). Appendix values used | Plan correction #3 confirmed |
| D7 | 2026-10-27 | One receptor set for all hazards: x = 5, 10, 20, 30, 50, 100 m; y = 1.5 m; z = 0 | Plan correction #2 |
| D8 | 2026-10-27 | Hazard distances (1.6 / 4.7 / 25 kW/m²) from one jet-flame call on a 160-point log grid (0.5–300 m) + linear interpolation | Same result as bisection (±2 cm) at 1/25 of the cost for blends |
| D9 | 2026-10-27 | Blend QRA: explicit component set (`create_component_set`) with CH4 default leak frequencies for all fuels (placeholder) | Resolves Phase 1 blend failure; Joshi et al. (2025) frequencies to replace the placeholder (week 4) |
| D10 | 2026-10-27 | Flag: BST overpressure saturates at ≈1.01 kPa beyond ~40 m (identical at 50 and 100 m) | Far-field floor of the BST curve, not physics → do not report "≈1 kPa at 50 m" as a finding |
| D11 | 2026-10-27 | Flag: heat flux receptors inside the visible flame (e.g., 10 m for CH4, flame ≈12 m) give non-physical values (≥200 kW/m²) | Report hazard distances instead of in-flame point fluxes |
| D12 | 2026-11-12 | Laura's QRA inputs read from the **uncompressed** thesis PDF (App. D): seed **4416226**, nearby people Z ~ U(1, **93**) m (not 31), pipe 2 in, refueling 0, TNO 10 s, head impact. `src/h2ng/qra.py` reproduces PLL, FAR and AIR of all 4 cases exactly (`tests/test_qra_laura.py`) | Earlier mismatch (AIR 2.1e-9 vs 2.28e-10) came only from the unreadable seed and Z range |
| D13 | 2026-11-12 | HyRAM+ GUI draws occupants with `numpy.random.default_rng(seed)`, per person X then Z (constant Y draws nothing); `qra.occupants()` copies this | Verified against GUI position table (seed 5225267) and against Laura's results |
| D14 | 2026-11-12 | Flag: Laura's **H2 winter** QRA used gas detection credit **0** (all others 0.9, Fig. D-5). With 0.9 its AIR would be 3.786e-10 (10× lower). Phase 2 uses 0.9 for every case | The H2 summer–winter difference in the thesis comes from this setting, not from the weather |
| D15 | 2026-11-12 | `failure_set` = 0 vehicles is always passed. Without it the API adds default dispenser failures (+15 % on the 100 % release frequency) that do not exist at a regulator station. Bug fixed in `qra_check.py` (old results/qra/qra_common_set.csv superseded by qra_4fuels.csv) | Matches the GUI with Refueling Demands = 0 |
| D16 | 2026-11-12 | Blend QRA run with **two** common frequency sets (HyRAM+ CH4 defaults and H2 defaults, applied to every fuel) until the Joshi et al. (2025) table is available | Same basis for pure fuels and blends; shows how much the frequency choice alone moves AIR |
| D17 | 2026-11-12 | Flag: AIR depends strongly on the occupant seed: 100 seeds (H2 summer, Laura's inputs) give AIR from ~1.9e-17 to 2.5e-9, median 7.7e-10; Laura's value is ~20th percentile | Input to SO4 (uncertainty); one AIR value per case is not enough |
| D18 | 2026-11-12 | HyRAM+ AIR definition: FAR = PLL·1e8 / (N·8760 h); AIR = FAR · exposed hours / 1e8 | Read from `hyram/qra/risk.py`; needed to compare with point individual risk (e.g. Vasconcelos 2026) |
| D19 | 2026-11-12 | Laura's GUI blend QRA failed with "Name (man) not found in CoolProp" (Fig. D-8); the API with an explicit component set runs blends | Confirms the Phase 1 limitation and its fix |

| D20 | 2026-11-16 | Leak-frequency basis for blends = **Joshi et al. (2025)**: HyRAM+ CH4 frequencies for NG, B1 and B2, H2 frequencies for pure H2 (`run_qra(..., freq_species="joshi")`). HyRAM+ 6.1 defaults equal Joshi's Table 2 (taken from v5.1.1) for valves, pipe, flanges and joints (`tests/test_frequencies_joshi.py`, 8 tests) | Same frequency basis as the reference study of the same network; answers the open question of D16 |
| D21 | 2026-11-16 | Flag: Joshi's Table 6 lists H2 frequencies ~2× NG, while Table 2 (HyRAM+ μ) gives H2 values much lower than CH4 (e.g., joints −11.75 vs −3.44). Internal inconsistency of the paper; we follow Table 2 (the HyRAM+ parameters) | Recorded so the choice is traceable |
| D22 | 2026-11-16 | Naming: Joshi B1 = 20 % H2, B2 = 40 % H2; Phase 1 (Laura) B1 = 10 %, B2 = 20 %. Reports always state the % H2 | Avoid confusion when comparing |
| D23 | 2026-11-16 | Proposed spec v1.1 (pressure 1.4–10 bar, Joshi leak sizes, Canadian NG composition, 40 % H2) written as comments in `spec/scenarios.yaml`; inactive until M1 approval | Joshi reports 5.5 bar network / 1.4 bar station; Phase 1 used 10 bar |
| D24 | 2026-11-16 | Second verification layer started: `scripts/validation_guo.py`, case M-8 (Lowesmith & Hankinson 2012) of Guo et al. (2023). HyRAM+ 6.1 mass flow within −8 % to +2 % of measurements with Cd = 0.85, +8 % to +20 % with Cd = 1. Gas temperature and Cd must be taken from the original paper | Guo used HyRAM+ 4.1 and does not list T or Cd for M-8 |

## D25 — Base metodológica de SO3/SO4 (Ehrhart et al. 2025; Schroeder & Brooks 2024)
- Manual v6.0 (SAND2025-04942): FAR/AIR = Ec. 36–37 (confirma D18); frecuencias lognormales, se usa la mediana e^μ; mezclas usan los conteos de componentes de H₂ gaseoso; UQ (§2.6) solo existe en la versión Python: frecuencias de fuga, probabilidades del dispensador y ubicación de ocupantes.
- SAND2024-09878: muestreo hipercubo latino (scipy LatinHypercube), 1000 muestras; PLL de 1e-4 a 1e-12; la ubicación de ocupantes es el factor más influyente (coincide con nuestro estudio de 100 semillas).
- Plan SO4 (sem. 10–11): LHS sobre 2–3 parámetros + ubicación; sensibilidad por regresión lineal sobre datos log-estandarizados + gráficos de dispersión; revisar convergencia. Lazo simple primero; doble lazo (aleatorio × epistémico) solo si el presupuesto de cómputo alcanza.

## D26 — Semana 6 (SO3): sensibilidad del riesgo (AIR) por un-parámetro-a-la-vez
- `scripts/qra_oat.py`: 19 QRA completos (configuración de Laura, semilla 4416226, política de frecuencias "joshi"), x_h2 ≤ 0.20 (P1). El diámetro de fuga no se barre: el QRA usa las 5 clases de tamaño de HyRAM+ (0.01–100 % del área del tubo).
- `src/h2ng/sensitivity.py`: % de cambio, índice normalizado S = (ΔY/Y0)/(ΔX/X0) (NaN si X0 = 0, p. ej. ángulo 0°) y ranking por |% de cambio| máximo. `tests/test_sensitivity.py` (4 pruebas con respuesta conocida).
- Resultado preliminar (rangos v1.0-draft, sin aprobar): AIR — ángulo −100/−96 %, presión −71/+51 %, Cd −43/−23 %, T ambiente −5/+18 %, % H₂ −7/+3 %, T gas −1/+2 %. El ángulo pesa porque los ocupantes están a nivel del suelo (y = 0): un chorro vertical se aleja de ellos. Pregunta abierta para los asesores.
- `scripts/regenerate_all.py`: un solo comando regenera todo (criterio de M2).

## D27 — Rangos aprobados: especificación v1.1 (hito M1, 18 nov 2026)
- Los asesores delegaron la elección de rangos al estudiante. Criterio: conservar el caso base de la Fase 1 (10 % H₂, 20 mm, 10 bar abs) para mantener la verificación, y ampliar con los valores canadienses de Joshi et al. (2025).
- Presión (abs): 2.41, 4.0, 6.51, 10, 12 bar (1.4 y 5.5 barg de Joshi/CSA Z662 + 1 atm). Fugas: 1, 2.5, 6, 10, 19, 20, 25.4, 50.8 mm (áreas 1/10/100 % de Joshi; 50.8 mm = diámetro completo del tubo de 2 in). x_h2: 0–0.20 (P1), 0.30, 0.40 (Joshi B2), 1.0; se quita 0.50 (la llama no converge, D13). Cd: 0.6, 0.8, 0.85 (mejor ajuste Guo/M-8, D24), 1.0.
- Composición canadiense de GN: verificación aparte (+5.5 % en LFL, D24), no variable OAT.
- Corridas: runs/2026-11-18_*_oat+fact (80 escenarios, 80 ok) y runs/2026-11-18_2001_qra_oat (21 QRA, 21 ok).
- Hallazgo: con 5.5 barg (red real) el AIR es 7.0e-8, 39 % menor que con 10 bar (1.14e-7); con 1.4 barg (estación) 9.0e-9 (−92 %). Pregunta para los asesores: ¿10 bar como caso base conservador o 5.5 barg como caso realista?

## D28 — Validación con los 6 ensayos de Lowesmith & Hankinson (2012) (SO1, 1 dic 2026)
- `scripts/validation_lh2012.py`: ensayos 1–3 (GN) y 4–6 (GN + ~24 % H₂), orificios 20/35/50 mm, ~60 barg (Tabla 1, p. 110). Del artículo: Cd = 0.9 (p. 113), presión manométrica + 1.013 bar, composición del GN (93 % CH₄, 5 % C₂H₆, 0.3 % C₃H₈, 1.7 % N₂). Supuesto: T del gas 288 K (no publicada).
- Boquilla ficticia `ewan` en los 6 ensayos: la `yuce` por defecto falla con la mezcla a 60 bar (error de entalpía de CoolProp).
- Resultados: caudal GN +4…+13 %, mezcla +5…+24 % (ensayo 5: el propio experimento da 7.2 vs 8.4 kg/s); largo de llama −11…+29 %; fracción radiada +42…+68 % en ambos gases, también con el caudal medido (modo B) → viene de la correlación de X_rad de `_flame.py`. FAC2 = 1.00 en todas las salidas (métricas de Saturnino et al. 2027).

## D29 — Semana 8 (SO3, paso 3): diseño factorial reducido para interacciones
- `scripts/factorial_w8.py`: dos diseños 3⁴ completos (81 + 81 corridas), niveles mín./medio/máx. de la spec v1.1, H₂ 0–0.20 (P1).
  - Física: fuga (6, 20, 50.8 mm) × presión (2.41, 6.51, 10 bar abs) × ángulo (0, 45, 90°) × H₂ (0, 10, 20 %).
  - QRA (configuración de Laura, frecuencias "joshi"): presión × ángulo × Cd (0.6, 0.85, 1.0) × H₂.
- `src/h2ng/factorial.py`: descomposición de la suma de cuadrados (diseño balanceado) en efectos principales, interacciones de dos factores y orden superior; `tests/test_factorial.py` (3 pruebas con respuesta conocida).
- `scripts/factorial_report.py`: % de la variación explicada (escala lineal) → `results/factorial/shares.csv` y `figures/w8/`.
- Resultados: consecuencias → la fuga explica 66–86 %; interacciones fuga × presión y fuga × ángulo 4–9 %. AIR → ángulo 51 %, presión × ángulo 27 %, presión 15 %, Cd 2 %. El % de H₂ explica < 0.5 % y no interactúa con ningún factor: su efecto es pequeño en todas las condiciones.
- Interpretación: la presión solo pesa en el riesgo cuando la fuga es horizontal (a nivel de las personas); con fuga vertical el AIR cae varios órdenes de magnitud para cualquier presión. Por eso el OAT (hecho a 0°) sobreestimaba el peso aislado de la presión y del Cd.
- Verificación: corrida repetida en el computador del estudiante (Windows, 4 procesos; física 611 s, QRA ≈ 46 min) con diferencias máximas de 0.13 % frente a la corrida de prueba.

## D30 — Decisiones de los asesores (reunión del 2 dic 2026)
- Ubicación de las personas: parámetro FIJO, siempre con la semilla de la Fase 1 (4416226), para que los resultados sean reproducibles y comparables con la tesis de Laura. En el Monte Carlo (SO4) no se tratará como variable incierta.
- Presión del caso base: la de la Fase 1, 10 bar abs (1 MPa). Las demás presiones de la spec v1.1 se mantienen solo como análisis de sensibilidad.
- Alcance (propuesta del estudiante en la reunión, a confirmar por los asesores): cumplir SO1–SO4 hasta el Monte Carlo. Las mejoras a supuestos se hacen desde el script (probabilidades de ignición con `ign_probs`, frecuencias de fuga acotadas CH₄/H₂); la modificación de las ecuaciones de la librería de HyRAM+ (fracción radiada, viento, boquilla para mezclas) queda como recomendación para la Fase 3.


## D31 — CoolProp 8.0.0 calcula mal la llama de mezclas con ≥ 35 % H₂ (9 dic 2026)
- Hallazgo: en la comparación con Joshi, la fracción radiada a 40 % H₂ salió 0.039 en el computador del estudiante (CoolProp 8.0.0) y 0.133 en la prueba (CoolProp 8.1.0); a 5.5 barg el AIR resultó ≈ 1e-12 (no creíble).
- Verificación: jet_flame_analysis con ambas versiones a 2.41, 6.51, 10 y 12 bar y x_h2 = 0.05–0.40 y 1.0. Resultados idénticos para 0–30 % H₂ y para H₂ puro; con 8.0.0, a 35 % la llama falla y a 40 % la fracción radiada es ≈ 3.4 veces menor. Ningún resultado de 0–20 % H₂ (alcance P1) está afectado.
- Acción: venv actualizado a CoolProp 8.1.0 y fijado en requirements.txt; comparación con Joshi repetida (runs/*_joshi_* con 8.1.0). Las corridas 2026-12-09_1319/1320 quedan excluidas. En la base de datos v1, las filas con 35–99 % H₂ calculadas con 8.0.0 se marcan valid = False (8 filas de física de 2026-11-18_1955_oat+fact).

## D32 — Comparación con Joshi et al. (2025), RESS 264, 111422 (9 dic 2026)
- Joshi (U. de Alberta, también Sherwood Park): GN, B1 (20 % H₂) y B2 (40 % H₂) en red de PE de 2" a 5.5 barg; frecuencias de HyRAM+ 5.1.1 con los MISMOS valores de GN para las mezclas (misma política que este proyecto); consecuencias con PHAST/SAFETI 9.0 y CFD. Nota: el "22–46 %" del resumen es el aumento recomendado de las distancias de separación de la CSA Z662, no un % de H₂.
- `scripts/joshi_compare.py`: GN, 20 % y 40 % H₂ a 10 bar abs (base) y 5.5 barg (Joshi); fuga de 20 mm para la física y QRA de Laura (semilla 4416226) → `results/joshi/comparison.csv`.
- Distancia a LFL frente al GN: +11.4 % / +26.2 % (10 bar) y +11.5 % / +26.5 % (5.5 barg) vs Joshi +10 % / +25 % → coincidencia muy buena entre HyRAM+ y PHAST/CFD (validación cruzada).
- Riesgo frente al GN: AIR +1.7 % / −8.3 % (10 bar) y +3.9 % / −11.6 % (5.5 barg) vs IR de Joshi +21.2 % / +54.3 % (zona comercial). Diferencia explicada por: (i) en HyRAM+ la radiación del chorro de fuego baja al agregar H₂ (distancia a 4.7 kW/m² 16.1 → 14.0 m a 10 bar) y domina el AIR de los ocupantes a nivel del suelo; (ii) Joshi usa nubes inflamables, alturas de nube y explosión con CFD cerca de edificios y riesgo individual en puntos fijos; (iii) AIR promedio de 582 ocupantes frente a IR por ubicación.

## D33 — Hito M3: base de datos congelada v1 (9 dic 2026)
- `scripts/freeze_database.py` une todas las corridas válidas de la spec v1.1 en `results/database_v1/physics.csv` y `qra.csv`, con la columna source_batch y la columna valid (D31), un `manifest.json` con huellas SHA-256 de cada archivo fuente y del resultado, y `DATA_DICTIONARY.md` (unidad y descripción de cada columna).
- Excluidas: corridas con la spec v1.0-draft (2026-10-27_1834, 2026-11-18_1933) y las de Joshi hechas con CoolProp 8.0.0 (D31). Las carpetas runs/ no se modifican.
