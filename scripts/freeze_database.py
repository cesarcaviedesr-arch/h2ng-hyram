"""
WEEK 9 - Milestone M3: frozen results database + data dictionary.

Merges every VALID run batch made with the approved specification v1.1 into two
tables, adds the batch name to each row, and writes a manifest with a SHA-256
fingerprint of each source file so anyone can check the data were not changed.

  Included (spec v1.1, all scenarios ok):
    physics : 2026-11-18_1955_oat+fact, 2026-12-06_1943_factorial_phys, *_joshi_phys
    qra     : 2026-11-18_2001_qra_oat,  2026-12-06_1954_factorial_qra,  *_joshi_qra
  Excluded (draft spec v1.0, superseded): 2026-10-27_1834_oat+fact, 2026-11-18_1933_qra_oat
  Excluded (CoolProp 8.0.0 error at 40 % H2): 2026-12-09_1319_joshi_phys, 2026-12-09_1320_joshi_qra

CoolProp 8.0.0 gives a wrong radiant fraction (or fails) for blends with >= 35 % H2
(0.039 instead of 0.133 at 40 %); 0-30 % H2 and pure H2 are identical to 8.1.0
(checked 9 Dec 2026, DECISIONS D31). Rows with x_h2 >= 0.35 that come from a batch
run with CoolProp 8.0.0 are kept but marked valid = False.

    python scripts/freeze_database.py
Output: results/database_v1/physics.csv, qra.csv, manifest.json, DATA_DICTIONARY.md
The raw runs/ folders are never modified.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "database_v1"

PHYSICS = ["2026-11-18_1955_oat+fact", "2026-12-06_1943_factorial_phys", "*_joshi_phys"]
QRA = ["2026-11-18_2001_qra_oat", "2026-12-06_1954_factorial_qra", "*_joshi_qra"]
EXCLUDED = {"2026-10-27_1834_oat+fact": "draft spec v1.0 (4 partial runs at 50 % H2, D13)",
            "2026-11-18_1933_qra_oat": "draft spec v1.0, superseded by 2026-11-18_2001",
            "2026-12-09_1319_joshi_phys": "CoolProp 8.0.0 error at 40 % H2 (D31), rerun with 8.1.0",
            "2026-12-09_1320_joshi_qra": "CoolProp 8.0.0 error at 40 % H2 (D31), rerun with 8.1.0"}
BAD_COOLPROP = "8.0.0"
BAD_X_H2 = 0.35

# column -> (unit, description)
DICTIONARY = {
    "source_batch": ("-", "Run folder in runs/ that produced the row"),
    "scenario_id": ("-", "Unique hash of the inputs (physics runs only)"),
    "design": ("-", "Design that generated the scenario: oat:<variable>, factorial, factorial_w8, joshi_w9"),
    "varied": ("-", "Variable changed in a one-at-a-time run (baseline = none)"),
    "fuel_label": ("-", "CH4, H2 or H2-xx% blend"),
    "x_h2": ("mol fraction", "Hydrogen fraction in the fuel (rest is CH4)"),
    "rel_pres_pa": ("Pa (absolute)", "Release (pipe) pressure; 1.0e6 = 10 bar Phase 1 baseline, 6.51325e5 = 5.5 barg"),
    "rel_temp_k": ("K", "Gas temperature in the pipe"),
    "amb_temp_k": ("K", "Ambient temperature"),
    "amb_pres_pa": ("Pa", "Ambient pressure"),
    "leak_diam_m": ("m", "Leak (orifice) diameter, physics runs only"),
    "rel_angle_deg": ("deg", "Release angle: 0 = horizontal, 90 = vertical upward"),
    "dis_coeff": ("-", "Discharge coefficient"),
    "nozzle": ("-", "Notional nozzle model (yuce = Yuceil/Otugen)"),
    "rel_humid": ("-", "Relative humidity (flame radiation)"),
    "bst_mach": ("-", "Baker-Strehlow-Tang flame speed (Mach number)"),
    "mass_flow_kg_s": ("kg/s", "Leak mass flow rate"),
    "lfl_molfrac": ("mol fraction", "Lower flammability limit of the fuel (Le Chatelier for blends)"),
    "lfl_streamline_m": ("m", "Distance along the plume centerline to the LFL"),
    "lfl_x_max_m": ("m", "Maximum horizontal reach of the LFL contour"),
    "lfl_y_min_m": ("m", "Lowest height of the LFL contour"),
    "lfl_y_max_m": ("m", "Highest height of the LFL contour"),
    "flame_length_m": ("m", "Visible jet flame length"),
    "radiant_fraction": ("-", "Fraction of combustion heat radiated (Panda & Hecht correlation)"),
    "radiant_power_w": ("W", "Total radiated power of the jet flame"),
    "flux_{x}m_kw": ("kW/m2", "Radiant heat flux at x = 5, 10, 20, 30, 50, 100 m (height 1.5 m)"),
    "dist_1.6kw_m": ("m", "Farthest distance with heat flux >= 1.6 kW/m2 (tolerable limit)"),
    "dist_4.7kw_m": ("m", "Farthest distance with heat flux >= 4.7 kW/m2 (pain / 2nd-degree burns)"),
    "dist_25kw_m": ("m", "Farthest distance with heat flux >= 25 kW/m2 (lethal)"),
    "flam_mass_kg": ("kg", "Flammable mass in the plume (BST overpressure model)"),
    "overp_{x}m_kpa": ("kPa", "Peak overpressure at x = 5 ... 100 m"),
    "impulse_{x}m_kpas": ("kPa*s", "Overpressure impulse at x = 5 ... 100 m"),
    "pll": ("fatalities/yr", "Potential loss of life (QRA)"),
    "far": ("fatalities per 1e8 person-h", "Fatal accident rate (QRA)"),
    "air": ("fatalities/person/yr", "Average individual risk (QRA); compare with CSA Z662 Annex B: 1e-6 acceptable, 1e-4 tolerable"),
    "status": ("-", "ok / partial / error"),
    "valid": ("-", "False = do not use (blend >= 35 % H2 computed with CoolProp 8.0.0, D31)"),
    "error": ("-", "Error message when a model failed"),
    "runtime_s": ("s", "Computing time of the scenario"),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find(patterns):
    batches = []
    for pat in patterns:
        hits = sorted(h for h in (ROOT / "runs").glob(pat) if h.name not in EXCLUDED)
        if "*" in pat:
            hits = hits[-1:]            # latest Joshi batch only
        elif not hits:
            sys.exit(f"Missing batch: runs/{pat}")
        batches += hits
    return batches


def merge(patterns):
    frames, sources = [], []
    for b in find(patterns):
        log = json.loads((b / "run_log.json").read_text())
        if float(log.get("spec_version", 0)) != 1.1:
            sys.exit(f"{b.name} is not spec v1.1")
        df = pd.read_csv(b / "results.csv")
        df.insert(0, "source_batch", b.name)
        bad_env = log.get("environment", {}).get("coolprop") == BAD_COOLPROP
        df["valid"] = (df.status == "ok") & ~(bad_env & (df.x_h2 >= BAD_X_H2) & (df.x_h2 < 1))
        frames.append(df)
        sources.append({"batch": b.name, "rows": len(df), "ok": int((df.status == "ok").sum()),
                        "invalid": int((~df.valid).sum()),
                        "sha256_results_csv": sha256(b / "results.csv"),
                        "environment": log.get("environment", {})})
    return pd.concat(frames, ignore_index=True), sources


def describe(col):
    for key, val in DICTIONARY.items():
        if "{x}" in key and col.startswith(key.split("{x}")[0]) and col.endswith(key.split("{x}")[1]):
            return val
    return DICTIONARY.get(col, ("?", "not documented"))


def dictionary_md(tables):
    lines = ["# Data dictionary - results database v1 (frozen)", "",
             f"Frozen on {time.strftime('%Y-%m-%d')} from runs made with specification v1.1 "
             "(HyRAM+ 6.1). Raw batches and SHA-256 fingerprints are listed in manifest.json.", ""]
    for name, df in tables.items():
        lines += [f"## {name}.csv ({len(df)} rows)", "", "| Column | Unit | Description |", "|---|---|---|"]
        lines += [f"| {c} | {describe(c)[0]} | {describe(c)[1]} |" for c in df.columns]
        lines.append("")
    lines += ["## Excluded batches", ""] + [f"- {k}: {v}" for k, v in EXCLUDED.items()]
    lines += ["", "## Notes", "",
              "- QRA: Laura Florez Phase 1 configuration, fixed occupants (seed 4416226), "
              "CH4 leak frequencies for NG and blends (Joshi et al. 2025 policy).",
              "- valid = False marks blends with 35-99 % H2 computed with CoolProp 8.0.0, which "
              "returns a wrong radiant fraction for them (DECISIONS D31). Filter with valid == True.",
              "- A scenario repeated in two batches (e.g. the baseline) appears once per batch; "
              "use source_batch to filter."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    phys, src_p = merge(PHYSICS)
    qra, src_q = merge(QRA)
    phys.to_csv(OUT / "physics.csv", index=False)
    qra.to_csv(OUT / "qra.csv", index=False)
    manifest = {"database": "v1", "frozen_on": time.strftime("%Y-%m-%d %H:%M"), "spec_version": 1.1,
                "physics": {"rows": len(phys), "sources": src_p,
                            "sha256": sha256(OUT / "physics.csv")},
                "qra": {"rows": len(qra), "sources": src_q, "sha256": sha256(OUT / "qra.csv")},
                "excluded": EXCLUDED}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (OUT / "DATA_DICTIONARY.md").write_text(dictionary_md({"physics": phys, "qra": qra}), encoding="utf-8")
    undocumented = [c for df in (phys, qra) for c in df.columns if describe(c)[0] == "?"]
    print(f"physics.csv: {len(phys)} rows from {len(src_p)} batches")
    print(f"qra.csv    : {len(qra)} rows from {len(src_q)} batches")
    print(f"all ok     : {bool((phys.status == 'ok').all() and (qra.status == 'ok').all())}")
    print(f"marked valid=False (CoolProp 8.0.0, >= 35 % H2): physics {int((~phys.valid).sum())}, qra {int((~qra.valid).sum())}")
    print(f"undocumented columns: {sorted(set(undocumented)) or 'none'}")
    print(f"-> {OUT}")
