import numpy as np

from ising.correlation import (
    CorrelationAccumulator,
    axis_profile,
    default_fit_kind,
    default_fit_range,
    default_subtraction,
    diagonal_profile,
    exp_prefactor,
    fit_exponential,
    fit_power_law,
    leave_one_out_means,
    radial_profile,
    two_point_2d,
)
from ising.exact import TC


def direct_two_point(s, dy, dx, periodic):
    s = s.astype(float)
    L, M = s.shape
    if periodic:
        return (s * np.roll(np.roll(s, -dy, 0), -dx, 1)).mean()
    a = s[: L - dy, : M - dx]
    b = s[dy:, dx:]
    return (a * b).mean()


def test_two_point_matches_direct():
    rng = np.random.default_rng(3)
    s = rng.choice([-1, 1], size=(12, 12)).astype(np.int8)
    for periodic in (True, False):
        C = two_point_2d(s, periodic)
        for dy, dx in ((0, 0), (1, 0), (0, 3), (2, 5), (6, 6)):
            assert np.isclose(C[dy, dx], direct_two_point(s, dy, dx, periodic), atol=1e-12)


def test_profiles_shapes():
    s = np.ones((16, 16), dtype=np.int8)
    C = two_point_2d(s, True)
    r, p = axis_profile(C, True)
    assert r[-1] == 8 and np.allclose(p, 1.0)
    rr, pr = radial_profile(C, True)
    assert np.allclose(pr, 1.0)


def test_accumulator_and_fits():
    rng = np.random.default_rng(0)
    L = 32
    acc = CorrelationAccumulator(L, True)
    for _ in range(40):
        acc.add(rng.choice([-1, 1], size=(L, L)).astype(np.int8))
    res = acc.result("mean")
    assert res["n_samples"] == 40
    assert np.isclose(res["G"][0], 1.0 - res["const"])
    assert np.all(np.abs(res["G"][1:]) < 0.1)  # uncorrelated spins
    # synthetic power law and exponential
    r = np.arange(1, 40.0)
    fp = fit_power_law(r, 3 * r ** -0.25, rmin=2, rmax=30)
    assert abs(fp["eta"] - 0.25) < 1e-9
    fe = fit_exponential(r, 2 * np.exp(-r / 5.0), rmin=2, rmax=30)
    assert abs(fe["xi"] - 5.0) < 1e-9
    fe2 = fit_exponential(r, 2 * np.exp(-r / 5.0) / np.sqrt(r), rmin=2, rmax=30, ornstein_zernike=True)
    assert abs(fe2["xi"] - 5.0) < 1e-9


def test_diagonal_profile_matches_direct():
    rng = np.random.default_rng(5)
    s = rng.choice([-1, 1], size=(10, 10)).astype(np.int8)
    n, d = diagonal_profile(two_point_2d(s, True), True)
    assert n[-1] == 5
    for k in n:
        both = 0.5 * (direct_two_point(s, k, k, True) + (s * np.roll(np.roll(s, -k, 0), k, 1)).mean())
        assert np.isclose(d[k], both, atol=1e-12)
    n, d = diagonal_profile(two_point_2d(s, False), False)
    assert np.isclose(d[3], direct_two_point(s, 3, 3, False), atol=1e-12)


def test_leave_one_out_means():
    x = np.arange(12.0).reshape(4, 3)
    jk = leave_one_out_means(x)
    assert jk.shape == x.shape
    assert np.allclose(jk[0], x[1:].mean(axis=0)) and np.allclose(jk[3], x[:3].mean(axis=0))
    assert leave_one_out_means(x[:1]) is None


def test_fit_jackknife_errors():
    """Identical jackknife samples give zero error; noisy ones a finite error, also when some
    jackknife samples have non-positive points inside the window."""
    r = np.arange(1, 40.0)
    G = 0.7 * r**-0.25
    fit = fit_power_law(r, G, err=0.01 * G, rmin=2, rmax=30, jackknife=[G, G, G])
    assert abs(fit["eta"] - 0.25) < 1e-12 and fit["eta_err"] < 1e-12
    rng = np.random.default_rng(2)
    jack = [G * (1 + 0.01 * rng.standard_normal(G.shape)) for _ in range(20)]
    jack[0][10] = -1e-3                       # a point that drops out of one jackknife sample
    fit = fit_power_law(r, G, err=0.01 * G, rmin=2, rmax=30, jackknife=jack)
    assert 0 < fit["eta_err"] < 0.05
    Gx = 2 * np.exp(-r / 5.0) / np.sqrt(r)
    fit = fit_exponential(r, Gx, rmin=2, rmax=30, prefactor=0.5, jackknife=[Gx, Gx])
    assert abs(fit["xi"] - 5.0) < 1e-9 and fit["xi_err"] < 1e-9 and fit["prefactor"] == 0.5


def test_conventions():
    assert default_subtraction(0.9 * TC) == "abs" and default_subtraction(TC) == "mean"
    assert default_fit_kind(TC) == "power" and default_fit_kind(1.1 * TC) == "exp"
    assert exp_prefactor(1.1 * TC) == 0.5 and exp_prefactor(0.9 * TC) == 2.0 and exp_prefactor(TC, False) == 0.0
    assert default_fit_range("power", 256) == (2, 64)
    lo, hi = default_fit_range("exp", 512, 1.2 * TC)          # [xi, 6 xi] with xi = 3.2
    assert (lo, hi) == (3, 19)


def test_accumulator_diagonal_and_reset():
    acc = CorrelationAccumulator(16, True, diagonal=True)
    acc.add(np.ones((16, 16), dtype=np.int8))
    assert len(acc.diagonals) == 1 and np.allclose(acc.diagonals[0], 1.0)
    acc.reset()
    assert acc.n == 0 and acc.diagonals == [] and acc.result() is None
