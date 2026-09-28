"""Generate equilibrium configurations and save them with full provenance.

Examples
    python scripts/sample_configs.py                       # default set (L = 512 and 1024)
    python scripts/sample_configs.py --L 256 --T 1.1 1.0 0.9 --seed 5
    python scripts/sample_configs.py --L 1024 --T 1.0 --max-abs-m 0.05      # -> ..._balanced
T is given in units of Tc.  Output: data/configs/<name>.npz + .json

--max-abs-m X keeps drawing equilibrium samples (every 2 equivalent sweeps, a fixed
interval chosen in advance) until one with |m| <= X turns up.  At Tc a typical sample
has |m| ~ L^(-1/8) (0.42 for L = 1024) and only ~1% of them have |m| < 0.05, so such a
"balanced" sample is a rare but perfectly valid member of the equilibrium ensemble;
the selection is recorded in the metadata and in the name suffix "_balanced".
"""
import argparse
import time

from _common import DATA, ROOT

from ising.exact import TC
from ising.io import save_config
from ising.sampler import IsingSampler


def make(L, t_over_tc, seed, n_equil, algorithm="wolff", init="up", periodic=True, outdir=None,
         max_abs_m=None, max_tries=5000, interval=2):
    T = t_over_tc * TC
    s = IsingSampler(L=L, T=T, periodic=periodic, seed=seed, init=init, algorithm=algorithm)
    t0 = time.perf_counter()
    s.equilibrate(n_equil)
    selection = None
    if max_abs_m is not None:
        k = max(1, round(interval * s.units_per_sweep()))     # fixed sampling interval, chosen before sampling
        tries = 0
        while abs(s.magnetization()) > max_abs_m:
            if tries >= max_tries:
                raise RuntimeError(f"no sample with |m| <= {max_abs_m} in {max_tries} tries")
            s.update(k)
            tries += 1
        selection = dict(max_abs_m=max_abs_m, tries=tries, interval_equivalent_sweeps=interval,
                         interval_units=k, note="equilibrium sample conditioned on |m| <= max_abs_m; "
                         "typical |m| at Tc is ~L^(-1/8)")
    dt = time.perf_counter() - t0
    meta = s.metadata()
    status = "equilibrated sample (precomputed)"
    if selection:
        status = f"equilibrated sample selected for |m| <= {max_abs_m:g} (precomputed)"
    meta.update(dict(n_equil_equivalent_sweeps=n_equil, wall_seconds=round(dt, 2), energy_per_site=s.energy_per_site(),
                     magnetization=s.magnetization(), source="scripts/sample_configs.py", status=status))
    if selection:
        meta["selection"] = selection
    name = f"L{L}_T{t_over_tc:.3f}Tc_seed{seed}" + ("_balanced" if selection else "")
    path = save_config((outdir or DATA / "configs") / name, s.spins, meta)
    extra = f", |m| <= {max_abs_m:g} after {selection['tries']} samples" if selection else ""
    shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
    print(f"{name}: e={meta['energy_per_site']:.4f} m={meta['magnetization']:+.4f} ({dt:.1f}s{extra}) -> {shown}")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--L", type=int, nargs="+", default=[512, 1024])
    ap.add_argument("--T", type=float, nargs="+", default=[1.5, 1.2, 1.1, 1.05, 1.0, 0.95, 0.9],
                    help="temperatures in units of Tc")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n-equil", type=int, default=200,
                    help="equilibration in equivalent sweeps (plus >= 4L cluster flips)")
    ap.add_argument("--algorithm", default="wolff", choices=["wolff", "metropolis"])
    ap.add_argument("--free", action="store_true", help="free boundaries instead of periodic")
    ap.add_argument("--max-abs-m", type=float, default=None,
                    help="keep sampling until |m| <= this value (name suffix _balanced)")
    ap.add_argument("--max-tries", type=int, default=5000)
    a = ap.parse_args()
    for L in a.L:
        for t in a.T:
            make(L, t, a.seed, a.n_equil, a.algorithm, periodic=not a.free, max_abs_m=a.max_abs_m,
                 max_tries=a.max_tries)


if __name__ == "__main__":
    main()
