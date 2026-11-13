"""WEEK 4 - AIR for the four Phase 1 fuels (CH4, B1, B2, H2), summer and winter,
with ONE component set and Laura's QRA configuration (src/h2ng/qra.py).

Two leak-frequency sets are run for every fuel, so blends and pure fuels are
compared on the same basis:
  freq='ch4' : HyRAM+ default methane frequencies for all fuels
  freq='h2'  : HyRAM+ default hydrogen frequencies for all fuels
(The Joshi et al. 2025 frequencies replace both once the table is available.)
Gas detection credit 0.9 in every case.

    python scripts/qra_check.py            # ~5-10 min (blends are slow)
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from h2ng.qra import run_qra, LAURA_SEED, COMPONENTS, OCCUPANT_GROUPS

FUELS = {"CH4": "ch4", "B1": {"H2": 0.1, "CH4": 0.9}, "B2": {"H2": 0.2, "CH4": 0.8}, "H2": "h2"}
SEASONS = {"summer": 303.15, "winter": 258.15}
OUT = ROOT / "results" / "qra"
OUT.mkdir(parents=True, exist_ok=True)

rows = []
for freq in ("ch4", "h2"):
    for name, fuel in FUELS.items():
        for season, t in SEASONS.items():
            try:
                r = run_qra(fuel, t, freq_species=freq)
                rows.append(dict(fuel=name, season=season, freq_set=freq, status="ok", **r))
            except Exception as e:
                rows.append(dict(fuel=name, season=season, freq_set=freq, status=f"error: {e}"))
            print(rows[-1], flush=True)

df = pd.DataFrame(rows)
df.to_csv(OUT / "qra_4fuels.csv", index=False)
json.dump({"seed": LAURA_SEED, "components": COMPONENTS, "occupants": OCCUPANT_GROUPS,
           "detection_credit": 0.9, "date": time.strftime("%Y-%m-%d %H:%M")},
          open(OUT / "qra_4fuels_inputs.json", "w"), indent=2)
print(df.pivot_table(index=["fuel"], columns=["freq_set", "season"], values="air"))
