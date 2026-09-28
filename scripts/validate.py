"""Physics validation against exact results.  Writes data/validation_report.md.

    python scripts/validate.py              # about 5 minutes on a 64-core workstation
    python scripts/validate.py --quick      # reduced statistics; prints the report, writes nothing

Sections: (1) unit tests of the kernels and exact formulas, (2) <e> and <|m|> vs Kaufman's exact
finite-torus energy and Onsager, (3) equilibration at Tc, (4) eta at Tc and xi(T) from the precomputed
G(r) tables, (5) the critical two-point function vs exact lattice results.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import time

import numpy as np
from _common import DATA, ROOT

from ising.batch import combine_chains, parallel_chains
from ising.correlation import fit_exponential, fit_power_law, leave_one_out_means
from ising.exact import (
    SPIN_AMPLITUDE,
    TC,
    correlation_length,
    diagonal_correlation_tc,
    energy_per_site,
    magnetization,
    torus_energy_per_site,
)


class Report:
    """Collects Markdown lines and echoes them."""

    def __init__(self):
        self.lines = []

    def __call__(self, s=""):
        print(s, flush=True)
        self.lines.append(s)

    def text(self):
        return "\n".join(self.lines) + "\n"


def unit_tests(out):
    out("## 1. Kernels and exact formulas (pytest)\n")
    files = [str(ROOT / "tests" / f) for f in
             ("test_kernels.py", "test_exact.py", "test_sampling_bias.py", "test_correlation.py")]
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *files],
                       capture_output=True, text=True, cwd=ROOT)
    out("```\n" + r.stdout.strip().splitlines()[-1] + "\n```\n")


def energy_and_magnetization(out, L, chains, samples):
    out(f"## 2. Energy and magnetization vs exact results (L = {L}, Wolff, {chains} chains × {samples} samples)\n")
    out(f"The finite-torus energy is Kaufman's exact partition function for the {L} × {L} periodic lattice; "
        "the L = ∞ columns are Onsager's.\n")
    out(f"| T/Tc | ⟨e⟩ MC | e exact ({L}² torus) | dev/σ | e exact (L=∞) | ⟨\\|m\\|⟩ MC | m exact (L=∞) |")
    out("|---|---|---|---|---|---|---|")
    for t in (1.5, 1.2, 1.1, 1.0, 0.95, 0.9, 0.8):
        T = t * TC
        res, _ = parallel_chains(L, T, n_chains=chains, seed0=500, n_equil=200, n_samples=samples, interval=2)
        c = combine_chains(res, "abs" if t < 1 else "mean")
        et = torus_energy_per_site(T, L)
        out(f"| {t:.2f} | {c['e_mean']:.5f} ± {c['e_err']:.5f} | {et:.5f} | {(c['e_mean'] - et) / c['e_err']:+.1f} "
            f"| {float(energy_per_site(T)):.5f} | {c['mabs_mean']:.4f} ± {c['mabs_err']:.4f} "
            f"| {float(magnetization(T)):.4f} |")
    out("\nBelow Tc, ⟨|m|⟩ on a finite lattice is slightly above the infinite-lattice m(T); above Tc it is O(1/L) "
        "rather than 0.\n")


def equilibration(out, L, chains, samples, n_equils):
    out(f"## 3. Equilibration check at Tc (L = {L}, {chains} chains × {samples} samples, "
        "samples every 2 equivalent sweeps)\n")
    out(f"| equilibration (equivalent sweeps, from the ordered state) | ⟨e⟩ | e exact ({L}² torus) | dev/σ |")
    out("|---|---|---|---|")
    et = torus_energy_per_site(TC, L)
    for neq in n_equils:
        res, _ = parallel_chains(L, TC, n_chains=chains, seed0=700 + neq, n_equil=neq, n_samples=samples, interval=2)
        c = combine_chains(res, "mean")
        out(f"| {neq} | {c['e_mean']:.5f} ± {c['e_err']:.5f} | {et:.5f} | {(c['e_mean'] - et) / c['e_err']:+.1f} |")
    out(f"\nWolff from the ordered state equilibrates a {L}² lattice at Tc within a few tens of equivalent sweeps; "
        "the default of 200 has a wide margin.\n")


def _load_table(p):
    with np.load(p) as f:
        return f["r"], f["G"], f["err"], f["G_chains"], json.loads(str(f["meta"]))


def precomputed_tables(out):
    out("## 4. Precomputed G(r) tables (data/correlation)\n")
    out("### 4a. Critical point: power-law exponent η (theory 1/4)\n")
    out("| L | ⟨e⟩ MC | e exact (torus) | dev/σ | fit window | η | chains × samples |")
    out("|---|---|---|---|---|---|---|")
    tables = sorted((DATA / "correlation").glob("*T1.000Tc.npz"), key=lambda q: int(q.name[1:].split("_")[0]))
    for p in tables:
        r, G, err, Gc, meta = _load_table(p)
        L = meta["L"]
        et = torus_energy_per_site(TC, L)
        ecol = f"{meta['e_mean']:.5f} ± {meta['e_err']:.5f} | {et:.5f} | {(meta['e_mean'] - et) / meta['e_err']:+.1f}"
        jack = leave_one_out_means(Gc)
        for rmin, rmax in dict.fromkeys(((4, L // 8), (8, L // 4), (L // 16, L // 4))):   # distinct windows, in order
            if rmax <= rmin + 2:
                continue
            fit = fit_power_law(r, G, err, rmin, rmax, jackknife=jack)
            out(f"| {L} | {ecol} | [{rmin}, {rmax}] | {fit['eta']:.4f} ± {fit['eta_err']:.4f} "
                f"| {meta['n_chains']}×{meta['n_samples_per_chain']} |")
            ecol = " | | "
    out("\nOn a periodic lattice the effective exponent drifts with the window: periodic images raise G(r) as "
        "r → L/2 and the short-distance region carries lattice corrections; the window a ≪ r ≪ L is where "
        "η ≈ 1/4 should be read off (section 5 compares G(r) directly with the exact lattice results).\n")
    out("### 4b. High-temperature side: correlation length from an Ornstein–Zernike fit vs exact ξ(T)\n")
    out("| L | T/Tc | fit window | ξ fit | ξ exact (L=∞) | ratio |")
    out("|---|---|---|---|---|---|")
    for p in sorted((DATA / "correlation").glob("*.npz")):
        r, G, err, Gc, meta = _load_table(p)
        if meta["T_over_Tc"] <= 1.0:
            continue
        L, T = meta["L"], meta["T"]
        jack = leave_one_out_means(Gc)
        xi = float(correlation_length(T))
        for rmin, rmax in ((max(2, round(xi)), round(6 * xi)), (max(3, round(2 * xi)), round(8 * xi))):
            rmax = min(rmax, L // 2)
            fit = fit_exponential(r, G, err, rmin, rmax, ornstein_zernike=True, jackknife=jack)
            if fit is None:
                continue
            out(f"| {L} | {meta['T_over_Tc']:.2f} | [{rmin}, {rmax}] | {fit['xi']:.3f} ± {fit['xi_err']:.3f} "
                f"| {xi:.3f} | {fit['xi'] / xi:.3f} |")
    out("\nξ_exact is the asymptotic decay length; a fit over a finite window with the leading r^(-1/2) e^(-r/ξ) "
        "form is a few per cent high at short distance and converges from above as the window moves out.\n")


def critical_two_point(out, L, chains, samples):
    out(f"## 5. Critical two-point function vs exact lattice results (L = {L}, {chains} chains × {samples} samples)\n")
    res, _ = parallel_chains(L, TC, n_chains=chains, seed0=900, n_equil=200, n_samples=samples, interval=2,
                             diagonal=True)
    c = combine_chains(res, "none")
    G, Gerr, D, Derr = c["G"], c["err"], c["D"], c["D_err"]
    out("Raw ⟨s(0) s(x)⟩ on the torus at T = Tc (nothing subtracted), along a lattice axis, x = (n, 0), and along "
        "a diagonal, x = (n, n).  Diagonal: exact infinite-lattice values (McCoy–Wu product formula, "
        "2/π, 16/(3π²), …).  Axis: exact 1/√2 at n = 1 (from e(Tc) = −√2), the asymptotic form A n^(−1/4) "
        f"with A = {SPIN_AMPLITUDE:.5f} (Wu, McCoy, Tracy, Barouch) elsewhere; that form carries lattice "
        "corrections at the smallest n.\n")
    out("| n | axis MC | axis exact / asymptotic (L=∞) | ratio | diagonal MC | diagonal exact (L=∞) | ratio |")
    out("|---|---|---|---|---|---|---|")
    for n in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64):
        if n > L // 8:
            break
        ax = 1 / np.sqrt(2) if n == 1 else SPIN_AMPLITUDE * n**-0.25
        dg = diagonal_correlation_tc(n)
        mark = "" if n == 1 else " (asympt.)"
        out(f"| {n} | {G[n]:.5f} ± {Gerr[n]:.5f} | {ax:.5f}{mark} | {G[n] / ax:.4f} "
            f"| {D[n]:.5f} ± {Derr[n]:.5f} | {dg:.5f} | {D[n] / dg:.4f} |")
    # finite-size correction: ratio - 1 = c r/L, fitted through the origin for 8 <= n <= max(16, L/16)
    nmax = max(16, L // 16)
    n = np.arange(8, nmax + 1)
    slopes = []
    for x, y in ((n / L, G[n] / (SPIN_AMPLITUDE * n**-0.25) - 1),
                 (n * np.sqrt(2) / L, D[n] / diagonal_correlation_tc(n) - 1)):
        slopes.append(float(np.sum(x * y) / np.sum(x * x)))
    out(f"\nThe diagonal agrees with the exact lattice values at short distance; the ratios then rise linearly in "
        f"r/L (r = n along the axis, n√2 along the diagonal).  Fitting ratio − 1 = c r/L for 8 ≤ n ≤ {nmax} gives "
        f"c = {slopes[0]:.2f} along the axis and c = {slopes[1]:.2f} along the diagonal: one isotropic correction.  "
        "It is the torus: in the operator product σ × σ = 1 + ε + … the energy operator (Δ_ε = 1) has a non-zero "
        "expectation value on the periodic L × L lattice, so G_torus/G_plane = 1 + c r/L + O((r/L)²).  The 1/√2 at "
        "n = 1 is the same statement as ⟨e⟩ = e_torus in section 2.\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="reduced statistics; print only (unless --output is given)")
    ap.add_argument("--output", default=None, help="report file (default data/validation_report.md; none with --quick)")
    a = ap.parse_args()
    out = Report()
    out("# Validation report\n")
    mode = " (quick mode: reduced statistics)" if a.quick else ""
    out(f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `scripts/validate.py`{mode}.  All errors are one standard "
        "error over independent chains.\n")
    t0 = time.perf_counter()
    unit_tests(out)
    if a.quick:
        energy_and_magnetization(out, L=32, chains=8, samples=50)
        equilibration(out, L=128, chains=16, samples=50, n_equils=(20, 200))
    else:
        energy_and_magnetization(out, L=64, chains=32, samples=200)
        equilibration(out, L=512, chains=60, samples=100, n_equils=(20, 50, 200, 1000))
    precomputed_tables(out)
    if a.quick:
        critical_two_point(out, L=128, chains=16, samples=50)
    else:
        critical_two_point(out, L=1024, chains=60, samples=200)
    print(f"\n(validation took {time.perf_counter() - t0:.0f} s)")
    target = pathlib.Path(a.output) if a.output else (None if a.quick else DATA / "validation_report.md")
    if target:
        target.write_text(out.text())
        print("wrote", target)


if __name__ == "__main__":
    main()
