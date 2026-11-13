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

