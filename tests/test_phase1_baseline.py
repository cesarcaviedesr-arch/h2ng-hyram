"""pytest: the HyRAM+ 6.1 API must reproduce the Phase 1 GUI values.
All quantities within 1 %. Overpressure receptors at y = 2 m: the GUI only
accepts integer positions, so Phase 1 ran y = 2 m although the thesis text
says 1.5 m (DECISIONS.md, D5)."""
import math, sys, warnings
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")
import hyram.phys.api as api
from h2ng import phase1_reference as ref

C = ref.COMMON
CASES = [(f, s) for f in ref.FUELS for s in ref.SEASONS]


def fluids(fuel, season):
    amb = api.create_fluid("AIR", ref.SEASONS[season], C["amb_pres_pa"])
    rel = api.create_fluid(ref.FUELS[fuel], C["rel_temp_k"], C["rel_pres_pa"])
    return amb, rel


@pytest.mark.parametrize("fuel,season", CASES)
def test_heat_flux(fuel, season):
    amb, rel = fluids(fuel, season)
    jf = api.jet_flame_analysis(amb, rel, C["leak_diam_m"], rel_angle=0, nozzle_key="yuce",
                                rel_humid=C["rel_humid"], create_temp_plot=False,
                                create_flux_plot=False, flux_coordinates=ref.FLUX_RECEPTORS)
    for gui, val in zip(ref.HEAT_FLUX[(fuel, season)], jf[2]):
        assert val == pytest.approx(gui, rel=0.01)


@pytest.mark.parametrize("fuel,season", CASES)
def test_overpressure_and_mass(fuel, season):
    amb, rel = fluids(fuel, season)
    op = api.compute_overpressure("bst", ref.OVERP_RECEPTORS, amb, rel, C["leak_diam_m"],
                                  bst_flame_speed=0.35, create_overpressure_plot=False,
                                  create_impulse_plot=False)
    for gui, val in zip(ref.OVERPRESSURE[(fuel, season)], op["overpressures"]):
        assert val == pytest.approx(gui, rel=0.01)
    for gui, val in zip(ref.IMPULSE[(fuel, season)], op["impulses"]):
        assert val == pytest.approx(gui, rel=0.01)
    if (fuel, season) in ref.FLAM_MASS:
        assert op["flam_or_det_mass"] == pytest.approx(ref.FLAM_MASS[(fuel, season)], rel=0.01)


@pytest.mark.parametrize("key", list(ref.LFL_DIST))
def test_lfl_distance(key):
    amb, rel = fluids(*key)
    p = api.analyze_jet_plume(amb, rel, C["leak_diam_m"], rel_angle=0, create_plot=False)
    assert p["streamline_dists"][0] == pytest.approx(ref.LFL_DIST[key], rel=0.01)
