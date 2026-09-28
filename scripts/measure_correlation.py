"""Measure G(r) with many independent Wolff chains in parallel and save the result.

Examples
    python scripts/measure_correlation.py                          # default temperature set, L = 512
    python scripts/measure_correlation.py --L 256 --T 1.2 --chains 64 --samples 400
T is given in units of Tc.  Output: data/correlation/L<L>_T<t>Tc.npz (+ .json summary)
"""
import argparse
import json

import numpy as np
from _common import DATA

from ising.batch import combine_chains, parallel_chains
from ising.correlation import (
    default_fit_range,
    default_subtraction,
    exp_prefactor,
    fit_exponential,
    fit_power_law,
    leave_one_out_means,
)
from ising.exact import TC, correlation_length, energy_per_site, magnetization
from ising.util import json_safe


def measure(L, t_over_tc, chains, samples, interval, n_equil, seed0, processes, periodic=True):
    T = t_over_tc * TC
    results, dt = parallel_chains(L, T, n_chains=chains, seed0=seed0, processes=processes,
                                  periodic=periodic, n_equil=n_equil, n_samples=samples, interval=interval)
    sub = default_subtraction(T)
    comb = combine_chains(results, subtract=sub)
    r, G, err = comb["r"], comb["G"], comb["err"]
    jack = leave_one_out_means(comb["G_chains"])
    summary = dict(L=L, T=T, T_over_Tc=t_over_tc, boundary="periodic" if periodic else "free",
                   algorithm="wolff", init="up", n_chains=chains, n_samples_per_chain=samples,
                   interval_equivalent_sweeps=interval,
                   interval_units_per_chain=[int(x["interval_units"]) for x in results],
                   n_equil_equivalent_sweeps=n_equil, seed0=seed0,
                   subtract=sub, wall_seconds=round(dt, 1), e_mean=comb["e_mean"], e_err=comb["e_err"],
                   e_exact_infinite=float(energy_per_site(T)), mabs_mean=comb["mabs_mean"],
                   mabs_err=comb["mabs_err"], m_exact_infinite=float(magnetization(T)),
                   xi_exact_infinite=float(correlation_length(T)), source="scripts/measure_correlation.py",
                   status="precomputed")
    if t_over_tc == 1.0:
        summary["fit_power_law"] = fit_power_law(r, G, err, rmin=4, rmax=L // 8, jackknife=jack)
    else:
        rmin, rmax = default_fit_range("exp", L, T)
        summary["fit_exponential"] = fit_exponential(r, G, err, rmin=rmin, rmax=min(L // 2, rmax), jackknife=jack,
                                                     prefactor=exp_prefactor(T))
    summary = json_safe(summary)
    name = f"L{L}_T{t_over_tc:.3f}Tc"
    out = DATA / "correlation"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{name}.npz", r=r, G=G, err=err, C=comb["C"], G_chains=comb["G_chains"],
                        m=np.concatenate([x["m"] for x in results]), e=np.concatenate([x["e"] for x in results]),
                        meta=json.dumps(summary))
    (out / f"{name}.json").write_text(json.dumps(summary, indent=2))
    fit = summary.get("fit_power_law") or summary.get("fit_exponential")

    def num(x, d):
        return "n/a" if x is None else f"{x:.{d}f}"

    fit_text = ("no fit" if not fit else
                f"eta = {num(fit['eta'], 4)} +- {num(fit['eta_err'], 4)}" if "eta" in fit else
                f"xi = {num(fit['xi'], 3)} +- {num(fit['xi_err'], 3)} (exact {num(summary['xi_exact_infinite'], 3)})")
    print(f"{name}: {chains} chains x {samples} samples in {dt:.0f}s; e = {comb['e_mean']:.5f} +- {comb['e_err']:.5f} "
          f"(infinite lattice {summary['e_exact_infinite']:.5f}); {fit_text}")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--L", type=int, default=512)
    ap.add_argument("--T", type=float, nargs="+", default=[1.5, 1.3, 1.2, 1.1, 1.05, 1.0],
                    help="temperatures in units of Tc")
    ap.add_argument("--chains", type=int, default=60)
    ap.add_argument("--samples", type=int, default=200)
    ap.add_argument("--interval", type=int, default=2, help="equivalent sweeps between samples")
    ap.add_argument("--n-equil", type=int, default=200, help="equilibration, equivalent sweeps")
    ap.add_argument("--seed0", type=int, default=1000)
    ap.add_argument("--processes", type=int, default=None, help="worker processes (default: half the CPUs)")
    ap.add_argument("--free", action="store_true", help="free boundaries instead of periodic")
    a = ap.parse_args()
    for t in a.T:
        measure(a.L, t, a.chains, a.samples, a.interval, a.n_equil, a.seed0, a.processes, not a.free)


if __name__ == "__main__":
    main()
