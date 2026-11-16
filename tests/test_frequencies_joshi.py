"""pytest: HyRAM+ 6.1 default leak-frequency parameters must equal those that
Joshi et al. (2025) took from HyRAM+ v5.1.1 (Table 2), so our QRA uses the same
frequency basis as the Sherwood Park reference study.
Joshi used the CH4 values for NG, B1 (20 % H2) and B2 (40 % H2), and the H2
values for pure H2. Leak fractions 1 %, 10 %, 100 % = HyRAM+ indices 2, 3, 4."""
import pytest
from hyram.qra.defaults.component_leak_frequencies import get_leak_frequency_set_for_species as freqs

# component -> {species: [(mu, sigma) at 1 %, 10 %, 100 %]}  (Joshi et al. 2025, Table 2)
JOSHI_T2 = {
    "valve":  {"ch4": [(-4.86, 1.44), (-5.81, 0.58), (-6.75, 1.24)], "h2": [(-9.82, 1.14), (-10.61, 0.63), (-12.24, 1.37)]},
    "pipe":   {"ch4": [(-5.90, 0.88), (-7.60, 0.62), (-9.30, 0.88)], "h2": [(-13.86, 1.25), (-14.59, 1.19), (-15.74, 1.85)]},
    "flange": {"ch4": [(-7.04, 0.71), (-9.34, 0.61), (-11.60, 0.71)], "h2": [(-8.33, 2.05), (-10.53, 0.72), (-12.74, 1.69)]},
    "joint":  {"ch4": [(-3.44, 0.63), (-5.39, 0.51), (-7.33, 0.57)], "h2": [(-11.75, 0.53), (-11.80, 0.61), (-11.96, 0.66)]},
}

@pytest.mark.parametrize("component", list(JOSHI_T2))
@pytest.mark.parametrize("species", ["ch4", "h2"])
def test_hyram61_equals_joshi_table2(component, species):
    p = freqs(species)[component]
    for i, (mu, sigma) in zip([2, 3, 4], JOSHI_T2[component][species]):
        assert p[i, 0] == pytest.approx(mu, abs=0.006)
        assert p[i, 1] == pytest.approx(sigma, abs=0.006)
