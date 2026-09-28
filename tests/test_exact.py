import numpy as np
import pytest
from exact_small import enumerate_moments

from ising.exact import (
    SPIN_AMPLITUDE,
    TC,
    correlation_length,
    diagonal_correlation_tc,
    dual_coupling,
    energy_per_site,
    magnetization,
    torus_energy_per_site,
    torus_free_energy_per_site,
)


def test_known_values():
    assert abs(TC - 2.269185314) < 1e-8
    assert abs(float(energy_per_site(TC)) + np.sqrt(2)) < 1e-9
    assert abs(float(energy_per_site(2.0)) + 1.745565) < 1e-5   # standard tabulated value
    assert abs(float(magnetization(2.0)) - 0.911319) < 1e-5
    assert float(magnetization(TC + 0.01)) == 0.0
    K = 0.3
    assert abs(np.tanh(dual_coupling(K)) - np.exp(-2 * K)) < 1e-12
    assert np.isinf(correlation_length(TC))
    assert abs(float(correlation_length(1.2 * TC)) - 3.2169) < 1e-3


def test_torus_energy_matches_enumeration():
    for L, T in ((3, 2.0), (4, 2.5), (4, TC)):
        ex = enumerate_moments(L, T, True)["E"] / L**2
        assert abs(torus_energy_per_site(T, L) - ex) < 1e-7


def test_torus_energy_approaches_onsager():
    e_inf = float(energy_per_site(1.5 * TC))
    assert abs(torus_energy_per_site(1.5 * TC, 32) - e_inf) < 1e-6
    # at Tc the finite-size correction is O(1/L) and negative
    d64 = torus_energy_per_site(TC, 64) - float(energy_per_site(TC))
    d128 = torus_energy_per_site(TC, 128) - float(energy_per_site(TC))
    assert d64 < 0 and 1.7 < d64 / d128 < 2.3


def test_torus_free_energy_matches_enumeration():
    for L, T in ((3, 1.7), (4, TC), (4, 3.0)):
        f_exact = -T * enumerate_moments(L, T, True)["lnZ"] / L**2
        assert abs(torus_free_energy_per_site(T, L) - f_exact) < 1e-10


def test_spin_amplitude():
    # A = 2^(5/24) e^(1/4) G^(-3) with Glaisher's constant G
    assert abs(SPIN_AMPLITUDE - 0.7033801577) < 1e-9


def test_diagonal_correlation_at_tc():
    assert diagonal_correlation_tc(0) == 1.0
    assert np.isclose(diagonal_correlation_tc(1), 2 / np.pi, rtol=1e-14)
    assert np.isclose(diagonal_correlation_tc(2), 16 / (3 * np.pi**2), rtol=1e-14)
    n = np.array([8, 64, 512])
    exact = diagonal_correlation_tc(n)
    assert exact.shape == n.shape and np.all(np.diff(exact) < 0)
    # approaches A (n sqrt 2)^(-1/4) with relative correction ~ -1/(64 n^2)
    ratio = exact / (SPIN_AMPLITUDE * (n * np.sqrt(2)) ** -0.25)
    assert np.allclose(ratio - 1, -1 / (64.0 * n**2), rtol=0.05, atol=1e-12)
    with pytest.raises(ValueError):
        diagonal_correlation_tc(-1)
