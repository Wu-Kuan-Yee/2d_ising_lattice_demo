import numpy as np

from ising.batch import combine_chains, parallel_chains, run_chain
from ising.exact import TC


def test_run_chain_and_combine():
    res = [run_chain(L=16, T=TC, seed=s, n_equil=20, n_samples=20, interval=1, diagonal=True) for s in range(4)]
    c = combine_chains(res, "none")
    assert c["n_chains"] == 4 and c["n_samples_per_chain"] == 20 and c["const"] == 0.0
    assert c["G"][0] == 1.0 and c["D"][0] == 1.0 and c["D"].shape == c["G"].shape == (9,)
    assert np.all(c["D_err"][1:] > 0)
    # errors are standard errors over the independent chains
    e_chain = [r["e"].mean() for r in res]
    assert np.isclose(c["e_err"], np.std(e_chain, ddof=1) / 2)
    assert np.isclose(c["e_mean"], np.mean(e_chain))
    c_abs = combine_chains(res, "abs")
    assert np.isclose(c_abs["const"], c["mabs_mean"] ** 2) and "D" in c_abs


def test_parallel_chains_are_reproducible():
    kw = dict(n_chains=3, seed0=5, processes=2, n_equil=5, n_samples=5, interval=1)
    a, _ = parallel_chains(8, TC, **kw)
    b, _ = parallel_chains(8, TC, **kw)
    assert [x["seed"] for x in a] == [5, 6, 7]
    assert all(np.array_equal(x["m"], y["m"]) and np.array_equal(x["e"], y["e"]) for x, y in zip(a, b, strict=True))
