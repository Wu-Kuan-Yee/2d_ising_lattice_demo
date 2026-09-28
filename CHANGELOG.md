# Changelog

## 1.1.0 — 2026-09-28

- `IsingSampler` accepts rectangular lattices (`M` columns); the kernels always did.
- `ising.measure`: `critical_configs`, `pair_correlation`, `triple_correlation`, `draw`, with complex
  lattice-unit positions (origin on the middle site).
- `correlation.energy_field`, `correlation.three_point`, `correlation.three_point_map` (three-point products
  $\langle s\,s\,e\rangle$ with translation averaging, by `np.roll` or by FFT).
- Tests against direct sums and against Kaufman's energy on a rectangular torus.
- Published as a standalone repository, with its CI workflow in `.github/workflows/ci.yml`.

## 1.0.0 — 2026-09-23

First public release.

**Simulation**
- numba kernels for checkerboard and random-site Metropolis, and for Wolff cluster flips; periodic or free boundaries.
- `IsingSampler`: fixed-interval sampling, equilibration in equivalent sweeps.
- Parallel independent chains.

**Web lab**, five scenes:
- single Metropolis steps with all the arithmetic shown;
- a live lattice up to 2048² with statistics and the Onsager curves;
- the correlation function with jackknife errors and fits;
- zoom and majority-rule coarse graining;
- conformal maps (Möbius, $z^p$, $e^{sz}$, disc automorphism) with sub-pixel rendering and full-resolution export.

**Exact references**
- Onsager / Yang: $e(T)$, $m(T)$, $\xi(T)$.
- Kaufman: the finite-torus partition function, energy and free energy.
- The critical spin amplitude $A = 0.70338$ and the McCoy–Wu diagonal correlations at $T_c$.

**Data**
- Shipped equilibrium configurations ($L = 512, 1024$; $0.9$–$1.5\,T_c$, plus $|m|$-selected critical samples).
- $G(r)$ tables from 60 independent chains.
- The validation report.

**Quality**
- pytest suite covering: kernels against exact enumeration, exact formulas, sampling bias, estimators, maps, worker, REST/WebSocket API, JS/Python map agreement, and a headless-browser smoke test.
- Ruff lint and a CI workflow.
- Batch errors are standard errors over independent chains.
- Jackknife fits use consistent weights.
