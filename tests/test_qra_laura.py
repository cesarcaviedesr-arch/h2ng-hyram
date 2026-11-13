"""pytest: the QRA module must reproduce Laura's four Phase 1 QRA results
(thesis Appendix D, Figs. D-4 to D-7) with her seed 4416226.
H2 winter was run by Laura with gas detection credit 0 (Fig. D-5)."""
import sys, warnings
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")
from h2ng.qra import run_qra, occupants

# (fuel, ambient K, detection credit) -> (PLL, FAR, AIR) from the GUI screenshots
LAURA_QRA = {
    ("h2", 303.15, 0.9): (5.817e-07, 1.141e-05, 2.282e-10),   # Fig. D-4
    ("h2", 258.15, 0.0): (9.651e-06, 1.893e-04, 3.786e-09),   # Fig. D-5
    ("ch4", 303.0, 0.9): (2.641e-04, 5.180e-03, 1.036e-07),   # Fig. D-6 (GUI shows 303 K)
    ("ch4", 258.15, 0.9): (3.001e-04, 5.887e-03, 1.177e-07),  # Fig. D-7
}


def test_occupants_like_gui():
    locs, hours = occupants()
    assert len(locs) == 582 and sum(hours) == 582 * 2000
    assert all(1 <= x <= 311 and y == 0 and 1 <= z <= 93 for x, y, z in locs)
    assert 1 <= locs[0][0] <= 20 and 1 <= locs[0][2] <= 12        # the station worker


@pytest.mark.parametrize("key", list(LAURA_QRA))
def test_laura_qra(key):
    fuel, t, det = key
    r = run_qra(fuel, t, detection_credit=det)
    pll, far, air = LAURA_QRA[key]
    # GUI prints 4 significant figures
    assert r["pll"] == pytest.approx(pll, rel=1e-3)
    assert r["far"] == pytest.approx(far, rel=1e-3)
    assert r["air"] == pytest.approx(air, rel=1e-3)
