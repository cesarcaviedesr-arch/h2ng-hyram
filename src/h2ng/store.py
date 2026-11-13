"""
store.py - writes a batch to runs/<date>_<name>/ :
  scenarios.csv   inputs, one row per scenario
  results.csv     tidy records from runner/parse (always)
  results.parquet same table, if pyarrow is installed
  run_log.json    counts, wall time, spec version, software versions
Raw run folders are never edited by hand.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd


def new_batch_dir(root: Path, name: str) -> Path:
    out = Path(root) / "runs" / (time.strftime("%Y-%m-%d_%H%M") + f"_{name}")
    out.mkdir(parents=True, exist_ok=True)
    return out


def save_scenarios(out: Path, scenarios: list[dict]) -> None:
    pd.DataFrame(scenarios).to_csv(out / "scenarios.csv", index=False)


def save_results(out: Path, records: list[dict], **log_extra) -> dict:
    df = pd.DataFrame(records)
    df.to_csv(out / "results.csv", index=False)
    parquet = False
    try:
        df.to_parquet(out / "results.parquet", index=False)
        parquet = True
    except Exception:          # pyarrow not installed: CSV is enough
        pass
    st = df["status"] if "status" in df else pd.Series(dtype=str)
    log = dict(batch=out.name, n_scenarios=len(df), n_ok=int((st == "ok").sum()),
               n_partial=int((st == "partial").sum()), n_error=int((st == "error").sum()),
               sum_runtime_s=round(float(df.get("runtime_s", pd.Series([0])).sum()), 1),
               parquet=parquet, **log_extra)
    (out / "run_log.json").write_text(json.dumps(log, indent=2, default=str))
    return log
