"""Kernel throughput on this machine (single thread).

    python scripts/benchmark.py
"""
import time

from _common import ROOT  # noqa: F401  (puts the project on sys.path)

from ising.exact import TC
from ising.sampler import IsingSampler


def bench(L, T, algorithm, warm_sweeps, n):
    """Time ``n`` MC units after ``warm_sweeps`` equivalent sweeps from the ordered state."""
    s = IsingSampler(L=L, T=T, seed=1, algorithm=algorithm, init="up")
    s.run_sweeps(warm_sweeps)
    f0 = s.flipped_sites
    t0 = time.perf_counter()
    s.update(n)
    dt = time.perf_counter() - t0
    if algorithm == "metropolis":
        rate = n * L * L / dt
        print(f"metropolis L={L:5d} T={T / TC:.2f}Tc  {dt / n * 1e3:8.2f} ms/sweep   "
              f"{rate / 1e6:7.1f} M site updates/s")
    else:
        flipped = s.flipped_sites - f0
        cluster = flipped / n
        print(f"wolff      L={L:5d} T={T / TC:.2f}Tc  {dt / n * 1e6:8.1f} us/flip    "
              f"{flipped / dt / 1e6:7.1f} M sites/s  <cluster> = {cluster:.4g} sites = {cluster / (L * L):.2%} of N")


def main():
    bench(64, TC, "metropolis", 1, 5)     # compile / load the kernels
    bench(64, TC, "wolff", 1, 5)
    for L in (256, 512, 1024, 2048):
        bench(L, TC, "metropolis", 2, 10)
    for L in (256, 512, 1024, 2048):
        bench(L, TC, "wolff", 20, 200)
    for f in (1.1, 1.5):
        bench(1024, f * TC, "wolff", 20, 2000)


if __name__ == "__main__":
    main()
