**English** | [简体中文](README.md)

# 2D Ising Monte Carlo lab

An interactive numerical laboratory for the two-dimensional Ising model.  Real Monte Carlo
simulations run in Python (numba-compiled Metropolis and Wolff kernels) and a web page drives them:
flip single spins by hand, watch the phase transition happen, measure correlation functions with
honest error bars, coarse-grain critical configurations, and look at critical configurations
through a conformal map.  Every number the page shows comes from the actual simulation and is
checked against exact results (Onsager, Kaufman, McCoy–Wu).

> **Online demo (pure static, runs in your browser):** <https://wu-kuan-yee.github.io/2d_ising_lattice_demo/> —
> open the page and use it, no Python install needed.  All five interactive scenes are there:
> the live simulation runs in JavaScript in the browser (lattice up to 256 × 256) and the
> correlation scene shows the precomputed high-statistics tables shipped with the repository.
> For the full feature set (larger lattices, complete error analysis, server-side exports) run
> the Python version locally as described below.

![A configuration at T = 1.1 Tc and one at T = Tc, each shown with its image under the Möbius map w = 1/(z0 − z)](docs/images/conformal_comparison.png)

*Equilibrium configurations of the 1024 × 1024 lattice above $T_c$ (top) and at $T_c$ (bottom), each next to its image under the Möbius map $w = 1/(z_0-z)$.  Above $T_c$ the finite correlation length is stretched by a position-dependent factor; at $T_c$ there is structure on every scale.*

**Contents:**
[Quick start](#quick-start) ·
[The five scenes](#the-five-scenes) ·
[How the numbers are made](#how-the-numbers-are-made) ·
[Conformal pictures](#conformal-pictures) ·
[Batch experiments](#batch-experiments-without-the-browser) ·
[Validation](#validation) ·
[Data files](#data-files) ·
[Development](#development) ·
[References](#references)

## Model and conventions

$$
s_i=\pm1,\qquad H=-J\sum_{\langle ij\rangle}s_i s_j,\qquad P[s]=\frac{e^{-H/k_BT}}{Z},\qquad J=k_B=1,\qquad T_c=\frac{2}{\ln(1+\sqrt2)}\approx 2.2692 .
$$

The lattice is square, $L\times L$ (or an $L\times M$ rectangle), with nearest-neighbour coupling,
zero field, and periodic (default) or free boundaries.  $T_c$ is the infinite-lattice critical
temperature.  On a finite lattice nothing is singular, so the page draws the exact infinite-lattice
curves separately from the measured points.  Distances are in lattice spacings.

## Quick start

You need Python ≥ 3.10 and a current web browser.  All commands below run in the root folder of
the repository.

```bash
git clone https://github.com/Wu-Kuan-Yee/2d_ising_lattice_demo.git && cd 2d_ising_lattice_demo
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
ising-lab                                              # or: python -m server.app
```

Then open <http://127.0.0.1:8000>.  The header has an **English / 中文** language selector (the default
follows the browser language and the choice is remembered).  The first start compiles the numba
kernels, which takes a few seconds; after that they are cached.  The lab is developed and tested on Linux.  It is plain
Python plus numba and should also run on macOS and Windows, but those are untested.

| option | meaning |
| --- | --- |
| `--L 512` | initial lattice size of the live simulation (default 256) |
| `--T 2.5` | initial temperature (default $T_c$) |
| `--port 8000` | port |
| `--host 0.0.0.0` | serve other machines too, e.g. run on a workstation and open the page on the laptop at the projector.  The server has no authentication, so do this only on a trusted network. |

The page works offline because plotly.js is vendored.  The live chain runs in its own process and
is shared by every browser connected to the server.

## The five scenes

The status bar at the top always describes the live Markov chain:
- temperature, lattice size, algorithm;
- the Monte Carlo clock;
- the current energy per site $e$ and magnetization $m$;
- the phase: **equilibrating** or **sampling**.

Statistics (averages, histograms, $G(r)$) accumulate only in the sampling phase.  You enter it by
pressing *Start sampling* once you judge the chain equilibrated.  Any change of $T$, $L$, seed or
initial state returns the chain to equilibration and clears the statistics.

<table>
<tr><td width="50%"><img src="docs/images/scene1_single_flip.png" alt="Scene 1: a 10 x 10 lattice with the last Metropolis step highlighted"></td>
<td><b>1 · Lattice &amp; single flips.</b> A small lattice, up to 64 × 64.  Click a site or press <i>One Metropolis step</i>: the site and its neighbours are highlighted, and the page prints the local field, ΔE = 2 s<sub>i</sub>h<sub>i</sub>, the acceptance probability min(1, e<sup>−ΔE/T</sup>) and the random number that decided.  You can also run 10 or 100 steps, or whole sweeps.  <i>Shows:</i> configurations, local interaction, the Boltzmann weight, and what a Markov-chain update is.</td></tr>
<tr><td><img src="docs/images/scene2_phase.png" alt="Scene 2: live 512 x 512 lattice at Tc with time series, magnetization histogram and Onsager curves"></td>
<td><b>2 · Temperature &amp; phase transition.</b> A live lattice up to 2048².  Set the temperature with a slider or the T<sub>c</sub> presets, and choose Metropolis or Wolff, seed, initial state and boundary.  Start, pause, step, save or load a configuration.  Plots: time series of m and e, the distribution of m, ⟨e⟩ and ⟨|m|⟩ with autocorrelation-corrected errors, and the exact Onsager curves.  Three snapshot slots let you compare configurations side by side.  <i>Shows:</i> order, disorder, critical fluctuations, and finite-size rounding.</td></tr>
<tr><td><img src="docs/images/scene3_correlation.png" alt="Scene 3: G(r) at Tc on log-log axes, live and precomputed, with fits"></td>
<td><b>3 · Correlation function.</b> G(r) = ⟨s(x)s(x+r)⟩ − ⟨s⟩² along the lattice axes, accumulated from equilibrium samples with jackknife errors.  Linear, semi-log or log-log axes; exponential or power-law fits over a window you choose; reference lines r<sup>−1/4</sup> and the exact asymptotic form with the exact ξ(T); overlays of precomputed high-statistics tables.  <i>Shows:</i> the correlation length growing towards T<sub>c</sub>, the power law r<sup>−2Δ<sub>σ</sub></sup> with Δ<sub>σ</sub> = 1/8 for a ≪ r ≪ L, and finite-size bending near r ~ L/2.</td></tr>
<tr><td><img src="docs/images/scene4_coarse.png" alt="Scene 4: a critical configuration, a zoomed crop and repeated majority-rule block spins"></td>
<td><b>4 · Scaling &amp; coarse-graining.</b> A zoom crop (a sub-square magnified to full size) and majority-rule block spins (b = 2, 3, 4, repeated up to 3 times) of the live or a saved configuration.  <i>Shows:</i> scale invariance at T<sub>c</sub>, against a visible correlation length away from it.  This is coarse graining as the intuition behind the renormalization group, not a computed RG flow.</td></tr>
<tr><td><img src="docs/images/scene5_conformal.png" alt="Scene 5: a critical 1024 x 1024 configuration and its image under w = 1/(z0 - z)"></td>
<td><b>5 · Conformal map.</b> The square and its image under a conformal map:
<ul>
<li>the Möbius map w = 1/(z<sub>0</sub> − z), which gives the classic "notched half-disc" pictures;</li>
<li>z<sup>p</sup>;</li>
<li>e<sup>sz</sup>;</li>
<li>a disc automorphism.</li>
</ul>
Map parameters are on sliders and the picture re-renders live with sub-pixel averaging.  Options: lattice-grid overlay, shading by |f′|.  Full-resolution PNG export of pairs and 2 × 2 comparisons, each with a JSON record.  <i>Shows:</i> the position-dependent local rescaling made by a conformal map (see <a href="#conformal-pictures">below</a>).</td></tr>
</table>

## How the numbers are made

* **Metropolis** (checkerboard sweeps) is the textbook single-spin update.  At $T_c$ it suffers
  critical slowing down: the autocorrelation time grows like $\tau\sim L^{2.17}$ sweeps.  It will
  *not* equilibrate a large lattice in reasonable time, and that is itself worth showing.
* **Wolff** single-cluster flips equilibrate a $1024^2$ lattice at $T_c$ in a few seconds.  Started
  from a *random* configuration the clusters stay tiny for a long time, so the default initial
  state for Wolff is the ordered one.  The Monte Carlo clock for Wolff counts cluster flips.  To
  compare across temperatures it also counts *equivalent sweeps* = flipped sites / $N$.
* **Measurement intervals are fixed in advance.**  Sampling a Markov chain at trajectory-dependent
  times biases the sample.  An example of such a time is "after the flipped sites exceed $N$".
  The interval in MC units is therefore fixed once, when the sampling phase starts, and never
  adapted; `tests/test_worker.py` and `tests/test_sampling_bias.py` guard this.  Adaptive,
  time-budgeted steps are used only while equilibrating, to keep the page responsive.
* **Errors.** Errors of averages in the live view use the integrated autocorrelation time
  (Sokal's self-consistent window).  $G(r)$ and fitted parameters use a jackknife over blocks of
  about $2\tau_{\rm int}$ samples.  Precomputed tables and batch scripts use many independent
  chains, and their errors are standard errors over chains.
* **Connected correlation.** The subtracted constant is the ensemble average: $\langle m\rangle^2$
  at and above $T_c$, and $\langle|m|\rangle^2$ below $T_c$.  The second is the pure-phase
  convention: a finite periodic system visits both ordered states.  Nothing is ever subtracted
  frame by frame.  The fits use the exact asymptotic forms:
  - $r^{-1/2}e^{-r/\xi}$ above $T_c$ (Ornstein–Zernike);
  - $r^{-2}e^{-r/\xi}$ below $T_c$;
  - $r^{-\eta}$ at $T_c$.
* **Exact references.** The page and scripts compare against:
  - Onsager's $e(T)$ and Yang's spontaneous $m(T)$;
  - the exact correlation lengths $\xi^{-1}=2(K^*-K)$ above $T_c$ and $\xi^{-1}=4(K-K^*)$ below, with $\tanh K^*=e^{-2K}$;
  - Kaufman's exact energy and free energy of the finite $L\times L$ torus, the right reference for a periodic lattice;
  - the exact critical two-point function, $\langle s_0s_r\rangle\to A\,r^{-1/4}$ with $A=2^{5/24}e^{1/4}\mathcal A^{-3}=0.70338\ldots$ ($\mathcal A$ is Glaisher's constant), and the McCoy–Wu product formula for the diagonal.

  All of these are in `ising/exact.py`.
* **A critical configuration is not "balanced".**  On an $L\times L$ torus at $T_c$ the
  distribution of $m$ is broad and double-peaked, with $\langle|m|\rangle\approx1.0\,L^{-1/8}$.
  That is $0.42$ at $L=1024$, and only about 3 % of samples have $|m|<0.1$.  So one colour
  dominates and the largest cluster spans the system: with $\Delta_\sigma=1/8$ the order parameter
  decays only very slowly with $L$.  Pictures that look uniform on the scale of the box have a
  *finite* correlation length.  They come from a quench from a random start with local updates, or
  from $T$ slightly above $T_c$, and are not critical equilibrium states.  For display purposes
  `scripts/sample_configs.py --max-abs-m 0.05` draws equilibrium samples until one with
  $|m|\le0.05$ appears.  Such samples carry the suffix `_balanced`, record the selection in their
  metadata, and are atypical but legitimate members of the ensemble.
* Cluster-flip animations show the sampling process, not the time evolution of a material.

## Conformal pictures

Each output pixel $w$ of the mapped picture shows the spin of the lattice site containing
$z=f^{-1}(w)$.  The lookup takes the nearest site, with no interpolation, and pixels outside
$f(D)$ stay blank.  Where the map shrinks lattice cells below one pixel, the pixel is the area
average of a sub-pixel grid, so it turns grey instead of aliasing.  Where the map magnifies,
each cell is a solid block.  The maps are analytic, one-to-one on the domain and free of critical
points, so they preserve angles and have a smooth local magnification $|f'(z)|$.

The default family is the Möbius map $w=1/(z_0-z)$ on the square $[-\tfrac12,\tfrac12]^2$, with
the pole half a side beyond the right edge ($z_0=1$).  All four edges become circular arcs through
$w=0$:
- the right edge becomes the outer semicircle;
- the left edge becomes the notch;
- the top and bottom edges become unit circles centred at $\pm i$.

$|f'|=1/|z_0-z|^2$ varies by a factor of 10 across the square.  So the notch shows the
configuration shrunk to fine texture and the rim shows it magnified.

The picture makes the conformal invariance of the critical continuum limit *plausible*; it is
not a statistical test.  The lattice cut-off is stretched along with everything else, and a
periodic sample is a torus, not a region of the plane.  A quantitative test would compare
$\langle\sigma(z_1)\sigma(z_2)\rangle_D=|f'(z_1)|^{1/8}|f'(z_2)|^{1/8}\langle\sigma(f(z_1))\sigma(f(z_2))\rangle_{f(D)}$
using independent simulations on both regions with matched boundary conditions.  That is not
part of this lab.

## Batch experiments without the browser

All computation lives in the `ising` package; the web server is only a front end.  The scripts
run from the project directory.  Temperatures are given in units of $T_c$.

```bash
python scripts/benchmark.py                                            # kernel throughput on this machine
python scripts/sample_configs.py --L 512 1024 --T 1.5 1.1 1.0 0.9      # equilibrium samples -> data/configs/
python scripts/sample_configs.py --L 1024 --T 1.0 --max-abs-m 0.05     # critical sample with |m| <= 0.05 -> ..._balanced
python scripts/measure_correlation.py --L 512 --T 1.2 1.1 1.0          # G(r) from 60 parallel chains -> data/correlation/
python scripts/make_conformal_figures.py --L 1024                      # conformal pictures -> figures/
python scripts/validate.py                                             # physics checks -> data/validation_report.md
bash scripts/run_batch_all.sh                                          # regenerate every shipped dataset and figure
```

`measure_correlation.py` runs independent Wolff chains in parallel processes, by default on half
the logical CPUs.  Each chain equilibrates for 200 equivalent sweeps from the ordered state and
then records a sample every 2 equivalent sweeps.  `run_batch_all.sh` takes about 20 minutes on a
64-core workstation and a few hours on a laptop.

Single-thread speed on the development machine (AMD Threadripper) is about:
- Metropolis: 90 M site updates/s;
- Wolff: 33 M cluster sites/s, i.e. about 5 ms per cluster flip for a $1024^2$ lattice at $T_c$.

The package can also be used directly:

```python
from ising.sampler import IsingSampler
from ising.exact import TC

s = IsingSampler(L=256, T=TC, algorithm="wolff", init="up", seed=1)
s.equilibrate(200)                   # equivalent sweeps
k = s.units_per_sweep()              # fixed sampling interval, chosen before sampling
m = []
for _ in range(1000):
    s.update(k)
    m.append(abs(s.magnetization()))
```

`IsingSampler(L=256, M=2048)` gives an $L\times M$ lattice (rows $\times$ columns).  The module `ising.measure`
wraps the sampler for correlation-function measurements at chosen positions:
`critical_configs` yields equilibrium configurations, `pair_correlation` and `triple_correlation` average
$s(z_1)s(z_2)$ and the connected $s(0)s(z_2)e(z_3)$ over them with block errors, and `draw` plots a configuration or
its image under a map $w=f(z)$.  Positions there are complex numbers in lattice units with the origin on the middle
site.

## Validation

`scripts/validate.py` writes [`data/validation_report.md`](data/validation_report.md).  It takes
about 2 minutes on 64 cores; `--quick` gives a smoke test in seconds.  The current report shows:

* **Energy.** $\langle e\rangle$ at seven temperatures ($L=64$) agrees with Kaufman's exact
  finite-torus energy to within about one standard error, at a precision of $10^{-4}$–$10^{-3}$.  At $L=512$ and
  $T_c$ it agrees within $0.5\sigma$ after 20 equivalent sweeps of equilibration.
* **Correlation length.** Ornstein–Zernike fits of $G(r)$ reproduce the exact $\xi(T)$ to about
  1 % when the fit window starts at $2\xi$.
* **Critical two-point function.** At $T_c$ ($L=1024$), $G$ along the diagonal agrees with the
  exact lattice values to $0.07\,\%$ at $n=1$ ($2/\pi$) and $0.15\,\%$ at $n=2$ ($16/3\pi^2$).
  At $n=1$ along the axis it agrees with $1/\sqrt2$.  At larger distances the ratio to the plane
  value grows as $1+c\,r/L$, with the same $c\approx0.5$ along the axis and the diagonal.  This is
  the torus correction from the energy operator ($\Delta_\varepsilon=1$) in $\sigma\times\sigma$.
* The kernels are also compared with exact enumeration of small lattices, in the test suite.

## Data files

* **Configurations.** `data/configs/<name>.npz` plus `.json` holds int8 spins and metadata: model,
  $L$, $T$, $T/T_c$, boundary, seed, initial state, algorithm, MC clock, equilibration, energy,
  magnetization, and the producing script or *saved from the live simulation*.
  - Shipped samples are named `L<L>_T<t>Tc_seed<s>` (with `_balanced` for the $|m|$-selected
    critical samples).
  - Files saved from the page start with `live_`.
* **Correlation tables.** `data/correlation/L<L>_T<t>Tc.npz` plus `.json` hold $r$, $G(r)$, the
  per-chain $G$, the raw $C(r)$, all sample magnetizations and energies, and a summary with the
  sampling settings, exact references and a fit.  The page labels them *precomputed* wherever
  they appear.
* **Pictures.** `figures/` receives exported PNGs, each with a JSON record of the map, the sample
  metadata and the render geometry.  It is not version-controlled; see
  [`figures/README.md`](figures/README.md).

Load a configuration in Python with `ising.io.load_config(path)`, which returns
`(spins, metadata)`.

## Development

```bash
pip install -e ".[dev]"                 # pytest, ruff, the HTTP test client
python -m pytest                        # the whole suite (~15 s)
python -m pytest -m "not slow"          # without starting the server
ruff check .
```

The suite covers the following:
- kernels against exact enumeration;
- the exact formulas;
- the absence of stopping-time bias;
- correlation estimators and fits;
- the conformal maps and renderer;
- the worker (fixed sampling interval, command validation);
- the REST/WebSocket API, with the real worker process;
- the agreement of the browser's map code with the Python maps (needs `node`);
- the static demo site in `docs/` (`tests/test_static_site.py`, a plain HTTP server plus headless browser).

A browser smoke test drives all five scenes in headless Chromium and fails on any JavaScript
error.  To enable it, run `pip install -e ".[ui]"` and then `python -m playwright install chromium`;
the static-site test uses the same dependencies.

[`docs/architecture.md`](docs/architecture.md) describes the processes, the WebSocket protocol and
the REST API.  The CI workflow `.github/workflows/ci.yml` runs lint, tests, a quick validation and the
browser test on every push.

```
ising/      computation, no web code: kernels, sampler, exact results, correlation, batch,
            coarse graining, conformal maps and rendering, figures, file I/O
server/     FastAPI app (REST + WebSocket), live-chain worker process, single-flip demo lattice
web/        the page: index.html, app.js, one scene_*.js per scene, conformal_maps.js, vendored plotly.js
scripts/    batch experiments, figure export, validation, benchmark, static-demo data export
tests/      pytest suite
data/       shipped configurations and G(r) tables, validation report
docs/       architecture notes, README images, static GitHub Pages demo (index.html, static/, data/)
figures/    exported pictures (not version-controlled)
.github/    CI workflow
```

The static demo page consists of plain static files and is published by GitHub Pages directly
from `docs/`.  `i18n.js`, `conformal_maps.js` and `plotly-basic.min.js` in `docs/static/` are
copies of the files in `web/`; after changing the configurations or correlation tables in
`data/`, run `python scripts/make_static_data.py` to regenerate `docs/data/*.json`.

## References

* L. Onsager, *Crystal statistics. I. A two-dimensional model with an order-disorder transition*, Phys. Rev. **65**, 117 (1944).
* B. Kaufman, *Crystal statistics. II. Partition function evaluated by spinor analysis*, Phys. Rev. **76**, 1232 (1949); see also P. D. Beale, Phys. Rev. Lett. **76**, 78 (1996).
* C. N. Yang, *The spontaneous magnetization of a two-dimensional Ising model*, Phys. Rev. **85**, 808 (1952).
* T. T. Wu, *Theory of Toeplitz determinants and the spin correlations of the two-dimensional Ising model. I*, Phys. Rev. **149**, 380 (1966).
* B. M. McCoy and T. T. Wu, *The Two-Dimensional Ising Model*, Harvard University Press (1973).
* T. T. Wu, B. M. McCoy, C. A. Tracy and E. Barouch, *Spin-spin correlation functions for the two-dimensional Ising model: exact theory in the scaling region*, Phys. Rev. B **13**, 316 (1976).
* N. Metropolis, A. W. Rosenbluth, M. N. Rosenbluth, A. H. Teller and E. Teller, *Equation of state calculations by fast computing machines*, J. Chem. Phys. **21**, 1087 (1953).
* U. Wolff, *Collective Monte Carlo updating for spin systems*, Phys. Rev. Lett. **62**, 361 (1989).
* A. D. Sokal, *Monte Carlo methods in statistical mechanics: foundations and new algorithms*, in *Functional Integration* (Cargèse 1996), Springer (1997).

## License and citation

MIT License, see [`LICENSE`](LICENSE).  The vendored plotly.js is MIT-licensed as well
([`web/vendor/LICENSE-plotly.js.txt`](web/vendor/LICENSE-plotly.js.txt)).  If you use the lab in
teaching material or a publication, please cite it as described in [`CITATION.cff`](CITATION.cff).
