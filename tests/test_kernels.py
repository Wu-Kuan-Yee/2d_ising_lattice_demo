import numpy as np
import pytest
from exact_small import enumerate_moments

from ising import kernels
from ising.correlation import integrated_autocorrelation_time
from ising.sampler import IsingSampler


def numpy_energy(s, periodic):
    s = s.astype(np.int64)
    if periodic:
        return -(s * np.roll(s, -1, 0)).sum() - (s * np.roll(s, -1, 1)).sum()
    return -(s[:-1] * s[1:]).sum() - (s[:, :-1] * s[:, 1:]).sum()


@pytest.mark.parametrize("periodic", [True, False])
def test_energy_kernel_matches_numpy(periodic):
    rng = np.random.default_rng(1)
    for L in (3, 8, 17):
        s = rng.choice(np.array([-1, 1], dtype=np.int8), size=(L, L))
        assert kernels.energy(s, periodic) == numpy_energy(s, periodic)


def test_local_field():
    s = np.ones((4, 4), dtype=np.int8)
    s[0, 1] = -1
    assert kernels.local_field(s, 0, 0, True) == 2      # up (3,0)=1, down=1, left (0,3)=1, right=-1
    assert kernels.local_field(s, 0, 0, False) == 0     # down=1, right=-1


def _stat_error(x):
    x = np.asarray(x, float)
    tau = integrated_autocorrelation_time(x)
    return x.std() * np.sqrt(2 * tau / len(x))


@pytest.mark.parametrize("periodic", [True, False])
@pytest.mark.parametrize("algorithm", ["metropolis", "wolff"])
def test_sampling_matches_exact_enumeration(periodic, algorithm):
    """4x4 lattice at T=2.5: <E>, <|M|>, <M^2> from MC vs exact enumeration (within 4 sigma)."""
    L, T = 4, 2.5
    ex = enumerate_moments(L, T, periodic)
    s = IsingSampler(L=L, T=T, periodic=periodic, seed=7, algorithm=algorithm, init="random")
    s.update(2000)
    n = 60000
    E = np.empty(n); M = np.empty(n)
    for k in range(n):
        s.update(1)
        E[k] = s.energy()
        M[k] = s.spins.sum()
    for name, series, exact in (("E", E, ex["E"]), ("|M|", np.abs(M), ex["absM"]), ("M2", M * M, ex["M2"])):
        err = _stat_error(series)
        dev = abs(series.mean() - exact)
        msg = f"{algorithm} {periodic} {name}: mc={series.mean():.4f} exact={exact:.4f} err={err:.4f}"
        assert dev < 4 * err + 1e-9, msg


def test_reproducible_with_seed():
    a = IsingSampler(L=32, T=2.3, seed=11, algorithm="wolff").update(50).spins.copy()
    b = IsingSampler(L=32, T=2.3, seed=11, algorithm="wolff").update(50).spins.copy()
    c = IsingSampler(L=32, T=2.3, seed=12, algorithm="wolff").update(50).spins.copy()
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_metropolis_zero_temperature_limit_orders():
    s = IsingSampler(L=16, T=0.3, seed=2, algorithm="metropolis", init="up")
    s.update(20)
    assert abs(s.magnetization()) > 0.99


def test_wolff_cluster_mask():
    s = IsingSampler(L=32, T=2.0, seed=5, algorithm="wolff", init="up")
    mask = s.wolff_step_with_mask()
    assert mask.sum() > 0
    assert s.flipped_sites == mask.sum()
