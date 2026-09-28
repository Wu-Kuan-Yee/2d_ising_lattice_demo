"""Batch experiments: independent Markov chains in parallel processes.

Every chain has its own seed, equilibrates from the ordered state (fast for Wolff,
see README) and then records one sample every ``interval`` MC units.  Chains are
statistically independent, so the error of a chain-averaged quantity is simply the
standard error over chains.
"""
import multiprocessing as mp
import os
import time

import numpy as np

from .correlation import CorrelationAccumulator
from .sampler import IsingSampler


def run_chain(L, T, periodic=True, seed=0, algorithm="wolff", init="up",
              n_equil=200, n_samples=200, interval=2, keep_last=False, diagonal=False):
    """One chain; returns chain-level summaries (mean C(r), m series, e series).

    ``n_equil`` and ``interval`` are in equivalent sweeps (see IsingSampler.run_sweeps).
    With ``diagonal=True`` the mean diagonal profile C(n, n) is returned as ``D_mean``.
    """
    s = IsingSampler(L=L, T=T, periodic=periodic, seed=seed, init=init, algorithm=algorithm)
    s.equilibrate(n_equil)
    # sampling interval in MC units, FIXED before sampling starts (a data-dependent
    # interval would bias the sample; see IsingSampler.run_sweeps)
    k_interval = max(1, int(round(interval * s.units_per_sweep())))
    acc = CorrelationAccumulator(L, periodic, diagonal=diagonal)
    e = np.empty(n_samples)
    for k in range(n_samples):
        s.update(k_interval)
        acc.add(s.spins)
        e[k] = s.energy_per_site()
    P = np.asarray(acc.profiles)
    out = dict(seed=seed, r=acc.r, C_mean=P.mean(axis=0), m=np.asarray(acc.mags), e=e,
               mc_time=s.mc_time[0], mc_unit=s.mc_time[1], equivalent_sweeps=s.equivalent_sweeps,
               interval_units=k_interval)
    if diagonal:
        out["D_mean"] = np.asarray(acc.diagonals).mean(axis=0)
    if keep_last:
        out["spins"] = s.spins.copy()
    return out


def _worker(args):
    return run_chain(**args)


def _pool_context():
    # fork shares the compiled kernels with the children; where it is unavailable (Windows)
    # spawned children load them from numba's on-disk cache
    return mp.get_context("fork" if "fork" in mp.get_all_start_methods() else "spawn")


def parallel_chains(L, T, n_chains=32, seed0=1000, processes=None, **chain_kwargs):
    """Run ``n_chains`` independent chains with seeds seed0, seed0+1, ... in parallel.

    Returns (list of run_chain results, wall seconds).  ``processes`` defaults to half the
    logical CPUs (at most ``n_chains``).
    """
    if processes is None:
        processes = max(1, min(n_chains, (os.cpu_count() or 2) // 2))
    jobs = [dict(L=L, T=T, seed=seed0 + k, **chain_kwargs) for k in range(n_chains)]
    # compile (or load) the kernels in the parent first so the workers find them ready
    run_chain(L=8, T=T, n_equil=1, n_samples=1, interval=1,
              **{k: v for k, v in chain_kwargs.items() if k not in ("n_equil", "n_samples", "interval")})
    t0 = time.perf_counter()
    with _pool_context().Pool(processes) as pool:
        results = pool.map(_worker, jobs)
    return results, time.perf_counter() - t0


def combine_chains(results, subtract="mean"):
    """Chain-averaged G(r) with standard errors over chains.

    ``subtract`` in {'mean', 'abs', 'none'} selects the constant <m>^2, <|m|>^2 or 0 (see
    ising.correlation).  If the chains recorded diagonal profiles, the unsubtracted
    diagonal C(n, n) and its error are returned as ``D`` and ``D_err``.
    """
    C = np.asarray([r["C_mean"] for r in results])            # (chains, R)
    m = np.concatenate([r["m"] for r in results])
    mabs = np.abs(m)
    n = len(results)
    if subtract == "mean":
        const = m.mean() ** 2
    elif subtract == "abs":
        const = mabs.mean() ** 2
    else:
        const = 0.0
    G_chains = C - const
    G = G_chains.mean(axis=0)

    def sem(x):        # standard error over chains (samples within a chain are correlated)
        return x.std(axis=0, ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.full(x.shape[1:], np.nan)

    e = np.concatenate([r["e"] for r in results])
    e_chain = np.array([r["e"].mean() for r in results])
    mabs_chain = np.array([np.abs(r["m"]).mean() for r in results])
    out = dict(r=results[0]["r"], G=G, err=sem(G_chains), C=C.mean(axis=0), const=const, n_chains=n,
               n_samples_per_chain=len(results[0]["m"]), m_mean=float(m.mean()),
               mabs_mean=float(mabs.mean()), m2_mean=float((m * m).mean()),
               e_mean=float(e.mean()), e_err=float(sem(e_chain)), mabs_err=float(sem(mabs_chain)),
               G_chains=G_chains)
    if all("D_mean" in r for r in results):
        D = np.asarray([r["D_mean"] for r in results])
        out.update(D=D.mean(axis=0), D_err=sem(D))
    return out
