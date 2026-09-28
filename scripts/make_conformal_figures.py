"""Export conformal pictures (square -> image under a conformal map) from saved equilibrium samples.

    python scripts/make_conformal_figures.py                       # Moebius map w = 1/(z0 - z), d = 0.5
    python scripts/make_conformal_figures.py --map power --a 0.5 --p 2
    python scripts/make_conformal_figures.py --critical-name L1024_T1.000Tc_seed1_balanced --suffix _balanced

Uses data/configs/L<L>_T<t>Tc_seed<seed>.npz (run scripts/sample_configs.py first).  Writes to
figures/: per-temperature raw PNG pairs (+ JSON with map and sample provenance), the row
figures, and the 2 x 2 comparison, with and without the grid overlay.
"""
import argparse

from _common import DATA, FIGURES

from ising.conformal import make_map
from ising.figures import comparison_figure, pair_figure, save_pair_pngs, temperature_label
from ising.io import load_config


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--L", type=int, default=1024)
    ap.add_argument("--noncritical", type=float, default=1.1, help="T/Tc of the non-critical sample")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--critical-name", default=None,
                    help="config name for the critical row (default L<L>_T1.000Tc_seed<seed>)")
    ap.add_argument("--noncritical-name", default=None)
    ap.add_argument("--suffix", default="", help="appended to the critical and comparison file names")
    ap.add_argument("--map", default="inversion", choices=["inversion", "power", "exp", "mobius"])
    ap.add_argument("--d", type=float, default=0.5, help="inversion: pole distance from the right edge")
    ap.add_argument("--a", type=float, default=0.5, help="power: offset of the square from the origin")
    ap.add_argument("--p", type=float, default=2.0, help="power: exponent")
    ap.add_argument("--s", type=float, default=2.5, help="exp: scale")
    ap.add_argument("--grid", type=int, default=64,
                    help="grid overlay spacing in sites (second version of each figure)")
    ap.add_argument("--dpi", type=int, default=200)
    a = ap.parse_args()
    params = dict(inversion=dict(d=a.d), power=dict(a=a.a, p=a.p), exp=dict(s=a.s), mobius={})[a.map]
    cmap = make_map(a.map, **params)
    FIGURES.mkdir(exist_ok=True)
    rows = []
    for t in (a.noncritical, 1.0):
        critical = t == 1.0
        default_name = f"L{a.L}_T{t:.3f}Tc_seed{a.seed}"
        name = (a.critical_name if critical else a.noncritical_name) or default_name
        spins, meta = load_config(DATA / "configs" / name)
        # the suffix marks a non-default critical sample; the non-critical row is unchanged
        kind = "critical" if critical else "noncritical"
        tag = f"{kind}_L{a.L}_T{t:.2f}Tc_{cmap.name}{a.suffix if critical else ''}"
        info = save_pair_pngs(spins, cmap, FIGURES / tag, meta)
        label = temperature_label(meta["T"])
        pair_figure(spins, cmap, label, dpi=a.dpi).savefig(FIGURES / f"{tag}_figure.png", dpi=a.dpi)
        pair_figure(spins, cmap, label, grid_every=a.grid, dpi=a.dpi).savefig(FIGURES / f"{tag}_figure_grid.png",
                                                                             dpi=a.dpi)
        g = info["geometry"]
        print(f"{tag} <- {name} (m = {meta.get('magnetization', float('nan')):+.3f}): "
              f"mapped PNG {g['width']:.0f}x{g['height']:.0f} px, supersample {g['supersample']:.0f}, "
              f"|f'| in [{g['mag_min']:.2f}, {g['mag_max']:.2f}]")
        rows.append((spins, label))
    tag = f"comparison_L{a.L}_{cmap.name}{a.suffix}"
    comparison_figure(rows, cmap, dpi=a.dpi).savefig(FIGURES / f"{tag}.png", dpi=a.dpi)
    comparison_figure(rows, cmap, grid_every=a.grid, dpi=a.dpi).savefig(FIGURES / f"{tag}_grid.png", dpi=a.dpi)
    print("wrote", (FIGURES / f"{tag}.png").relative_to(FIGURES.parent))


if __name__ == "__main__":
    main()
