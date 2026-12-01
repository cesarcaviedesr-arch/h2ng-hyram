"""SO1/SO3 validation: HyRAM+ 6.1 vs the six large-scale jet fires of
Lowesmith & Hankinson (2012), PSEP 90, 108-120 (Table 1).

Tests 1-3: natural gas; tests 4-6: natural gas + ~24 % H2 (vol).
Horizontal releases from 20, 35 and 50 mm holes at ~60 barg.

Inputs taken from the original paper:
  - Cd = 0.9 (authors' best agreement, section 5.1)
  - gauge pressure + 1.01325 bar = absolute pressure
  - NG composition: 93 % CH4, 5 % C2H6, 0.3 % C3H8, 1.7 % N2
Assumptions (not reported in the paper):
  - gas and ambient temperature 288.15 K
  - notional nozzle 'ewan' (Ewan & Moodie): the default 'yuce' fails for the
    H2 blend at 60 bar in HyRAM+ 6.1 (CoolProp enthalpy error)

Compared outputs: mass flow (orifice plate), flame extent (horizontal distance
from the release point to the visible flame tip) and radiant fraction F. Metrics as in Saturnino et al. (2027): MRB, MRSE, FAC2.

    python scripts/validation_lh2012.py
"""
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import hyram.phys.api as api
from hyram.phys import Flame, Orifice
from hyram.utilities import misc_utils

CD = 0.9
T_GAS = 288.15          # K, assumed
P_ATM = 101325.0        # Pa
NOZZLE = "ewan"

NG = {"ch4": 0.93, "c2h6": 0.05, "c3h8": 0.003, "n2": 0.017}
MIX = {k: v * 0.76 for k, v in NG.items()}
MIX["h2"] = 0.24

# test: (gas, hole mm, gauge bar, mass flow kg/s, flame extent m, radiant fraction F)
TESTS = {
    1: ("NG",  20, 59.4,  2.9, 19.8, 0.137),
    2: ("NG",  35, 61.5,  9.6, 37.8, 0.179),
    3: ("NG",  50, 58.8, 19.5, 49.9, 0.202),
    4: ("MIX", 20, 60.2,  2.7, 17.6, 0.130),
    5: ("MIX", 35, 60.8,  7.2, 30.7, 0.168),
    6: ("MIX", 50, 59.4, 16.9, 45.2, 0.188),
}
VARS = [("mdot", "Mass flow (kg/s)"), ("L", "Flame length (m)"), ("F", "Radiant fraction (-)")]


def run_test(gas, d_mm, p_barg, cd=CD):
    """Run one HyRAM+ jet flame and return mass flow, flame extent and radiant fraction."""
    amb = api.create_fluid("air", T_GAS, P_ATM)
    fuel = api.create_fluid(NG if gas == "NG" else MIX, T_GAS, p_barg * 1e5 + P_ATM)
    cons_mom, nn_t = misc_utils.convert_nozzle_model_to_params(NOZZLE, fuel)
    fl = Flame(fuel, Orifice(d_mm / 1000, Cd=cd), amb, theta0=0, y0=0,
               nn_conserve_momentum=cons_mom, nn_T=nn_t)
    # flame extent in L&H = horizontal distance release point -> visible flame tip
    return {"mdot": float(fl.mass_flow_rate), "L": float(fl.birds_eye_flame_length),
            "F": float(fl.Xrad)}


def metrics(m, p):
    m, p = np.asarray(m), np.asarray(p)
    mrb = np.mean((m - p) / (0.5 * (m + p)))           # < 0 means overprediction
    mrse = np.mean((m - p) ** 2 / (0.25 * (m + p) ** 2))
    fac2 = np.mean((p / m >= 0.5) & (p / m <= 2.0))
    return mrb, mrse, fac2


def main():
    for mode in ("A", "B"):
        report(mode)


def report(mode):
    """A: Cd = 0.9 for all tests (full chain).
    B: Cd adjusted per test so that HyRAM+ reproduces the measured mass flow
       (mass flow scales linearly with Cd); isolates the flame model, as in Han & Zhou (2026)."""
    rows = []
    for t, (gas, d, pg, md, Lm, Fm) in TESTS.items():
        pred = run_test(gas, d, pg)
        if mode == "B":
            pred = run_test(gas, d, pg, cd=CD * md / pred["mdot"])
        rows.append({"test": t, "gas": gas, "d": d,
                     "meas": {"mdot": md, "L": Lm, "F": Fm}, "pred": pred})
    title = ("A) full chain: Cd = 0.9, HyRAM+ computes the mass flow" if mode == "A"
             else "B) flame model only: Cd adjusted to the measured mass flow")
    print("=" * 78 + f"\n{title}")

    print(f"HyRAM+ 6.1 vs Lowesmith & Hankinson (2012) | Cd={CD}, T={T_GAS} K, nozzle={NOZZLE}\n")
    print(f"{'Test':>4} {'Gas':>4} {'d':>3} | {'mdot m':>6} {'p':>6} {'err':>6} | "
          f"{'L m':>5} {'p':>5} {'err':>6} | {'F m':>5} {'p':>5} {'err':>6}")
    for r in rows:
        line = f"{r['test']:>4} {r['gas']:>4} {r['d']:>3} |"
        for k, _ in VARS:
            m, p = r["meas"][k], r["pred"][k]
            fmt = "{:6.2f} {:6.2f}" if k == "mdot" else ("{:5.1f} {:5.1f}" if k == "L" else "{:5.3f} {:5.3f}")
            line += " " + fmt.format(m, p) + f" {100 * (p - m) / m:+5.1f}% |"
        print(line.rstrip(" |"))

    print("\nMetrics (MRB < 0 = overprediction; ideal MRB 0, MRSE 0, FAC2 1)")
    for gas in ("NG", "MIX"):
        for k, label in VARS:
            if mode == "B" and k == "mdot":
                continue
            sel = [r for r in rows if r["gas"] == gas]
            mrb, mrse, fac2 = metrics([r["meas"][k] for r in sel], [r["pred"][k] for r in sel])
            print(f"  {gas:>3}  {label:<22} MRB {mrb:+.3f}  MRSE {mrse:.3f}  FAC2 {fac2:.2f}")

    out = Path("figures/validation")
    out.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, (k, label) in zip(axes, VARS):
        if mode == "B" and k == "mdot":
            ax.axis("off"); ax.text(0.5, 0.5, "Mass flow matched\nto measured values",
                                    ha="center", va="center", fontsize=11); continue
        for gas, color, name in (("NG", "#1f77b4", "Natural gas"), ("MIX", "#d62728", "NG + 24 % H$_2$")):
            sel = [r for r in rows if r["gas"] == gas]
            ax.scatter([r["meas"][k] for r in sel], [r["pred"][k] for r in sel],
                       s=55, color=color, label=name, zorder=3)
        vals = [r["meas"][k] for r in rows] + [r["pred"][k] for r in rows]
        lo, hi = 0, max(vals) * 1.15
        x = np.linspace(lo, hi, 2)
        ax.plot(x, x, "k-", lw=1, label="1:1")
        ax.plot(x, 1.2 * x, "k--", lw=0.8, label="±20 %")
        ax.plot(x, 0.8 * x, "k--", lw=0.8)
        ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
        ax.set_xlabel(f"Measured – {label}"); ax.set_ylabel(f"HyRAM+ 6.1 – {label}")
        ax.set_aspect("equal"); ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"HyRAM+ 6.1 vs Lowesmith & Hankinson (2012) jet fires – {title[3:]}", fontsize=10)
    fig.tight_layout()
    name = f"parity_lh2012_{mode}.png"
    fig.savefig(out / name, dpi=200)
    plt.close(fig)
    print(f"\nFigure saved: {out / name}\n")


if __name__ == "__main__":
    main()
