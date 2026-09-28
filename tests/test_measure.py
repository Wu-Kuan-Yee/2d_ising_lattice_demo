"""Rectangular lattices, the energy field, three-point products and the measure module."""
import numpy as np

from ising import kernels
from ising.correlation import energy_field, three_point, three_point_map
from ising.exact import TC, torus_energy_per_site
from ising.sampler import IsingSampler


def test_rectangular_sampler_energy_matches_kaufman():
    L, M = 16, 48
    s = IsingSampler(L=L, T=TC, M=M, algorithm="wolff", init="up", seed=11)
    assert s.spins.shape == (L, M) and s.N == L * M
    s.equilibrate(100)
    k = s.units_per_sweep()
    e = np.empty(6000)
    for n in range(e.size):
        s.update(k)
        e[n] = s.energy_per_site()
    # samples one sweep apart are correlated: error from 30 blocks
    blocks = e.reshape(30, -1).mean(axis=1)
    err = blocks.std(ddof=1) / np.sqrt(blocks.size)
    assert abs(e.mean() - torus_energy_per_site(TC, L, M)) < 4 * err + 1e-4
    assert s.metadata()["M"] == M


def test_energy_field_mean_is_minus_half_energy():
    rng = np.random.default_rng(3)
    spins = rng.choice(np.array([-1, 1], np.int8), size=(9, 13))
    e = energy_field(spins)
    assert abs(e.mean() + kernels.energy(spins, True) / (2 * spins.size)) < 1e-12


def test_three_point_against_direct_sums():
    rng = np.random.default_rng(5)
    spins = rng.choice(np.array([-1, 1], np.int8), size=(7, 11))
    e = energy_field(spins)
    a = (2, -3)
    bs = [(1, 1), (-2, 4), (3, 0), (0, -5)]
    Y, P, E = three_point(spins, a, bs)
    R, C = spins.shape
    s = spins.astype(float)
    P_direct = np.mean([s[i, j] * s[(i + a[0]) % R, (j + a[1]) % C] for i in range(R) for j in range(C)])
    assert abs(P - P_direct) < 1e-12 and abs(E - e.mean()) < 1e-12
    for k, b in enumerate(bs):
        y = np.mean([s[i, j] * s[(i + a[0]) % R, (j + a[1]) % C] * e[(i + b[0]) % R, (j + b[1]) % C]
                     for i in range(R) for j in range(C)])
        assert abs(Y[k] - y) < 1e-12
    W = 3
    Ymap, Pm, Em = three_point_map(spins, a, W)
    assert abs(Pm - P) < 1e-12
    for b0 in range(-W, W + 1):
        for b1 in range(-W, W + 1):
            y = three_point(spins, a, [(b0, b1)], energy=e)[0][0]
            assert abs(Ymap[b0 + W, b1 + W] - y) < 1e-12


def test_measure_coordinates_and_pair_correlation():
    from ising.measure import nearest_site, pair_correlation, site_z
    shape = (6, 10)
    z = site_z(shape)
    assert z[0, 0] == complex(-5, 3) and z[5, 9] == complex(4, -2) and z[3, 5] == 0
    i, j, zs = nearest_site(z + 0.3 - 0.2j, shape)
    assert np.array_equal(zs, z) and np.array_equal(i, np.arange(6)[:, None] + 0 * j)
    _, _, zs = nearest_site(np.array([0.5, 1.5, -0.5]), shape)      # halves always round up, never to even
    assert np.array_equal(zs, np.array([1, 2, 0]))
    rng = np.random.default_rng(1)
    configs = [rng.choice(np.array([-1, 1], np.int8), size=shape) for _ in range(40)]
    z1 = np.array([z[1, 2], z[3, 3]])
    z2 = np.array([z[1, 5], z[0, 7]])
    out = pair_correlation(configs, z1, z2, n_blocks=4)
    direct = np.mean([[c[1, 2] * c[1, 5], c[3, 3] * c[0, 7]] for c in configs], axis=0)
    assert np.allclose(out["G"], direct) and np.all(out["err"] > 0)
    out = pair_correlation(configs, z1[:1], z2[:1], copies=1)            # 3 x 3 translated copies
    direct = np.mean([np.mean([c[(1 + a) % 6, (2 + b) % 10] * c[(1 + a) % 6, (5 + b) % 10]
                               for a in (-1, 0, 1) for b in (-1, 0, 1)]) for c in configs])
    assert np.isclose(out["G"][0], direct)


def test_triple_correlation_against_direct_sums():
    from ising.measure import triple_correlation
    rng = np.random.default_rng(2)
    shape = (7, 9)
    # biased random spins, so that <s s> stays away from zero in every jackknife block
    configs = [rng.choice(np.array([-1, 1], np.int8), size=shape, p=[0.2, 0.8]) for _ in range(30)]
    z2, z3 = 3 + 1j, np.array([1 + 2j, -2 - 1j])
    out = triple_correlation(configs, z2, z3, n_blocks=5)
    Y, P, E = [], [], []
    for c in configs:
        s = c.astype(float)
        e = energy_field(s)
        L, M = shape
        # z = x + i y, site (i, j) -> (x, y) = (j - 4, 3 - i): a displacement (dx, dy) is (rows, columns) = (-dy, dx)
        pair = np.array([[s[i, j] * s[(i - 1) % L, (j + 3) % M] for j in range(M)] for i in range(L)])
        Y.append([np.mean([pair[i, j] * e[(i - int(b.imag)) % L, (j + int(b.real)) % M] for i in range(L)
                           for j in range(M)]) for b in z3])
        P.append(pair.mean())
        E.append(e.mean())
    G3 = np.mean(Y, axis=0) - np.mean(P) * np.mean(E)
    assert np.allclose(out["G3"], G3) and np.allclose(out["G2"], np.mean(P))
    assert np.allclose(out["R"], G3 / np.mean(P))
    # one call with a different second spin per triangle gives the same numbers as separate calls
    both = triple_correlation(configs, np.array([z2, 2 - 2j]), np.array([z3[0], z3[1]]), n_blocks=5)
    other = triple_correlation(configs, 2 - 2j, z3[1:], n_blocks=5)
    assert np.isclose(both["G3"][0], out["G3"][0]) and np.isclose(both["G3"][1], other["G3"][0])
