"""Regression test for the stopping-time bias: measurements must be taken at intervals
fixed in advance, not at trajectory-dependent times (see IsingSampler.run_sweeps)."""
import numpy as np

from ising.batch import run_chain
from ising.exact import TC, torus_energy_per_site


def test_fixed_interval_sampling_is_unbiased_at_Tc():
    L = 16
    es = np.array([run_chain(L=L, T=TC, seed=300 + k, n_equil=100, n_samples=400, interval=1)["e"].mean()
                   for k in range(24)])
    mean, err = es.mean(), es.std(ddof=1) / np.sqrt(len(es))
    exact = torus_energy_per_site(TC, L)
    assert abs(mean - exact) < 4 * err + 1e-4, f"mc {mean:.5f} +- {err:.5f} vs exact torus {exact:.5f}"
