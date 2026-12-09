# Data dictionary - results database v1 (frozen)

Frozen on 2026-12-09 from runs made with specification v1.1 (HyRAM+ 6.1). Raw batches and SHA-256 fingerprints are listed in manifest.json.

## physics.csv (167 rows)

| Column | Unit | Description |
|---|---|---|
| source_batch | - | Run folder in runs/ that produced the row |
| nozzle | - | Notional nozzle model (yuce = Yuceil/Otugen) |
| rel_humid | - | Relative humidity (flame radiation) |
| bst_mach | - | Baker-Strehlow-Tang flame speed (Mach number) |
| amb_pres_pa | Pa | Ambient pressure |
| x_h2 | mol fraction | Hydrogen fraction in the fuel (rest is CH4) |
| rel_pres_pa | Pa (absolute) | Release (pipe) pressure; 1.0e6 = 10 bar Phase 1 baseline, 6.51325e5 = 5.5 barg |
| leak_diam_m | m | Leak (orifice) diameter, physics runs only |
| rel_angle_deg | deg | Release angle: 0 = horizontal, 90 = vertical upward |
| amb_temp_k | K | Ambient temperature |
| rel_temp_k | K | Gas temperature in the pipe |
| dis_coeff | - | Discharge coefficient |
| scenario_id | - | Unique hash of the inputs (physics runs only) |
| design | - | Design that generated the scenario: oat:<variable>, factorial, factorial_w8, joshi_w9 |
| varied | - | Variable changed in a one-at-a-time run (baseline = none) |
| fuel_label | - | CH4, H2 or H2-xx% blend |
| mass_flow_kg_s | kg/s | Leak mass flow rate |
| lfl_molfrac | mol fraction | Lower flammability limit of the fuel (Le Chatelier for blends) |
| lfl_streamline_m | m | Distance along the plume centerline to the LFL |
| lfl_x_max_m | m | Maximum horizontal reach of the LFL contour |
| lfl_y_min_m | m | Lowest height of the LFL contour |
| lfl_y_max_m | m | Highest height of the LFL contour |
| flame_length_m | m | Visible jet flame length |
| radiant_fraction | - | Fraction of combustion heat radiated (Panda & Hecht correlation) |
| radiant_power_w | W | Total radiated power of the jet flame |
| flux_5m_kw | kW/m2 | Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m) |
| flux_10m_kw | kW/m2 | Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m) |
| flux_20m_kw | kW/m2 | Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m) |
| flux_30m_kw | kW/m2 | Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m) |
| flux_50m_kw | kW/m2 | Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m) |
| flux_100m_kw | kW/m2 | Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m) |
| dist_1.6kw_m | m | Farthest distance with heat flux >= 1.6 kW/m2 (tolerable limit) |
| dist_4.7kw_m | m | Farthest distance with heat flux >= 4.7 kW/m2 (pain / 2nd-degree burns) |
| dist_25kw_m | m | Farthest distance with heat flux >= 25 kW/m2 (lethal) |
| flam_mass_kg | kg | Flammable mass in the plume (BST overpressure model) |
| overp_5m_kpa | kPa | Peak overpressure at x = 5 ... 100 m |
| impulse_5m_kpas | kPa*s | Overpressure impulse at x = 5 ... 100 m |
| overp_10m_kpa | kPa | Peak overpressure at x = 5 ... 100 m |
| impulse_10m_kpas | kPa*s | Overpressure impulse at x = 5 ... 100 m |
| overp_20m_kpa | kPa | Peak overpressure at x = 5 ... 100 m |
| impulse_20m_kpas | kPa*s | Overpressure impulse at x = 5 ... 100 m |
| overp_30m_kpa | kPa | Peak overpressure at x = 5 ... 100 m |
| impulse_30m_kpas | kPa*s | Overpressure impulse at x = 5 ... 100 m |
| overp_50m_kpa | kPa | Peak overpressure at x = 5 ... 100 m |
| impulse_50m_kpas | kPa*s | Overpressure impulse at x = 5 ... 100 m |
| overp_100m_kpa | kPa | Peak overpressure at x = 5 ... 100 m |
| impulse_100m_kpas | kPa*s | Overpressure impulse at x = 5 ... 100 m |
| status | - | ok / partial / error |
| error | - | Error message when a model failed |
| runtime_s | s | Computing time of the scenario |
| valid | - | False = do not use (blend >= 35 % H2 computed with CoolProp 8.0.0, D31) |

## qra.csv (108 rows)

| Column | Unit | Description |
|---|---|---|
| source_batch | - | Run folder in runs/ that produced the row |
| x_h2 | mol fraction | Hydrogen fraction in the fuel (rest is CH4) |
| rel_pres_pa | Pa (absolute) | Release (pipe) pressure; 1.0e6 = 10 bar Phase 1 baseline, 6.51325e5 = 5.5 barg |
| amb_temp_k | K | Ambient temperature |
| rel_temp_k | K | Gas temperature in the pipe |
| dis_coeff | - | Discharge coefficient |
| rel_angle_deg | deg | Release angle: 0 = horizontal, 90 = vertical upward |
| varied | - | Variable changed in a one-at-a-time run (baseline = none) |
| pll | fatalities/yr | Potential loss of life (QRA) |
| far | fatalities per 1e8 person-h | Fatal accident rate (QRA) |
| air | fatalities/person/yr | Average individual risk (QRA); compare with CSA Z662 Annex B: 1e-6 acceptable, 1e-4 tolerable |
| runtime_s | s | Computing time of the scenario |
| status | - | ok / partial / error |
| valid | - | False = do not use (blend >= 35 % H2 computed with CoolProp 8.0.0, D31) |

## Excluded batches

- 2026-10-27_1834_oat+fact: draft spec v1.0 (4 partial runs at 50 % H2, D13)
- 2026-11-18_1933_qra_oat: draft spec v1.0, superseded by 2026-11-18_2001
- 2026-12-09_1319_joshi_phys: CoolProp 8.0.0 error at 40 % H2 (D31), rerun with 8.1.0
- 2026-12-09_1320_joshi_qra: CoolProp 8.0.0 error at 40 % H2 (D31), rerun with 8.1.0

## Notes

- QRA: Laura Florez Phase 1 configuration, fixed occupants (seed 4416226), CH4 leak frequencies for NG and blends (Joshi et al. 2025 policy).
- valid = False marks blends with 35-99 % H2 computed with CoolProp 8.0.0, which returns a wrong radiant fraction for them (DECISIONS D31). Filter with valid == True.
- A scenario repeated in two batches (e.g. the baseline) appears once per batch; use source_batch to filter.
