# h2ng-hyram — Phase 2 workflow (HyRAM+ 6.1, H2–NG blends) · v1.0

Python workflow that drives the HyRAM+ 6.1 API for consequence and risk modelling of
hydrogen–natural gas releases (Sherwood Park regulator station case).

## 1. Install (once)

> **Use Python 3.12 or 3.13, not 3.15.** `scipy<1.15` (required: newer SciPy breaks the
> HyRAM+ 6.1 ODE solver) has no wheels for Python ≥ 3.14.

Windows (PowerShell):
```powershell
py -3.13 -m venv venv
venv\Scripts\pip install -r requirements.txt
```
macOS / Linux:
```bash
python3.13 -m venv venv
venv/bin/pip install -r requirements.txt
```

## 2. Run

| Week | Command | What it produces |
|---|---|---|
| 1 | `python scripts/hyram_baseline.py` | `results/phase1/comparison.csv` – GUI vs API for the 8 Phase 1 physics scenarios |
| 1–5 | `python -m pytest -q` | Regression: Phase 1 physics (heat flux, overpressure, impulse, LFL incl. winter) **and** Laura's 4 QRA cases, all within tolerance |
| 4 | `python scripts/qra_laura.py [seed]` | Laura's QRA, H2 summer (seed 4416226 → AIR 2.282e-10, exact) |
| 4 | `python scripts/qra_check.py` | `results/qra/qra_4fuels.csv` – PLL/FAR/AIR for CH4, B1, B2, H2 × summer/winter, one component set |
| 3 | `python scripts/run_batch.py --workers 4` | `runs/<date>_oat+fact/` – scenarios.csv, results.csv (+ .parquet), run_log.json |
| 3 | `python scripts/make_figures.py` | `figures/*.png` for the weekly meeting |
| 6 | `python scripts/qra_oat.py --workers 4` | `runs/<date>_qra_oat/` – AIR one-at-a-time sweep (19 QRAs, Joshi frequencies) |
| 6 | `python scripts/sensitivity_report.py` | `results/sensitivity/ranking.csv`, `figures/w6/tornado4_*.png` – ranking incl. AIR |
| 8 | `python scripts/validation_lh2012.py` | `figures/validation/parity_lh2012_{A,B}.png` – HyRAM+ 6.1 vs 6 Lowesmith & Hankinson (2012) jet fires (NG and 24 % H₂) |
| 8 | `python scripts/factorial_w8.py --workers 4` | `runs/<date>_factorial_phys/`, `runs/<date>_factorial_qra/` – 3⁴ factorial designs (81 + 81 runs) |
| 8 | `python scripts/factorial_report.py` | `results/factorial/shares.csv`, `figures/w8/*.png` – main effects and interactions |
| 9 | `python scripts/joshi_compare.py --workers 2` | `runs/<date>_joshi_{phys,qra}/`, `results/joshi/comparison.csv` – NG / 20 % / 40 % H₂ vs Joshi et al. (2025) |
| 9 | `python scripts/freeze_database.py` | `results/database_v1/` – frozen database (physics.csv, qra.csv, manifest.json, DATA_DICTIONARY.md), milestone M3 |
| all | `python scripts/regenerate_all.py --workers 4` | **one command**: tests → physics batch → QRA → AIR sweep → ranking (M2 criterion) |

### Usage example (Python)
```python
import sys; sys.path.insert(0, "src")
from h2ng.runner import run_physics
from h2ng.qra import run_qra

sc = {"scenario_id": "demo", "fuel": {"H2": 0.2, "CH4": 0.8}, "rel_pres_pa": 1e6,
      "rel_temp_k": 288, "amb_temp_k": 303.15, "amb_pres_pa": 101325, "leak_diam_m": 0.02,
      "rel_angle_deg": 0, "dis_coeff": 1.0, "nozzle": "yuce", "rel_humid": 0.89, "bst_mach": 0.35}
rec = run_physics(sc)                     # one tidy record: LFL reach, flame, fluxes, overpressure...
print(rec["status"], rec["lfl_streamline_m"], rec["dist_4.7kw_m"])

print(run_qra("h2", 303.15))              # Laura's QRA configuration -> PLL, FAR, AIR
print(run_qra({"H2": 0.2, "CH4": 0.8}, 303.15, freq_species="ch4"))   # blend QRA
```

## 3. Structure

```
spec/scenarios.yaml          scenario specification (SO1, milestone M1)
src/h2ng/phase1_reference.py GUI values of Phase 1 (thesis appendices, uncompressed PDF)
src/h2ng/scenarios.py        builds one-at-a-time / factorial matrices with unique IDs
src/h2ng/runner.py           runs one scenario through the physics API; isolates errors; parallel
src/h2ng/parse.py            converts raw HyRAM+ outputs into tidy fields
src/h2ng/store.py            writes scenarios / results (CSV + Parquet) / run log to runs/
src/h2ng/qra.py              QRA with Laura's configuration (components, occupants, seed, models)
scripts/                     entry points (baseline, QRA, batch, figures)
tests/                       pytest regression against Phase 1 (physics + QRA)
runs/                        raw batch outputs (never edited by hand)
results/, figures/           derived tables and plots
DECISIONS.md                 every modelling choice and why
```

## 4. Rules
1. Every number in the report comes from a script, never typed by hand.
2. Every run stores inputs, versions, runtime and status next to its outputs.
3. Every modelling choice goes in `DECISIONS.md` with date and reason.
