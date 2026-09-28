"""Publication-style figures: original | f(z) | mapped, and the 2 x 2 comparison.

Layout follows the classic "square -> notched half-disc" pictures: the mapped picture
is drawn about 1.5x taller than the original square, so the magnified part of the image
is seen at a larger scale than the source and the shrunk part becomes fine grey texture.
The mapped picture is rendered at the panel's own pixel size with area-averaging
supersampling, so nothing is resampled at display time.

The functions return ``matplotlib.figure.Figure`` objects that are not registered with
pyplot (no global state, no backend switch); save them with ``fig.savefig(path)``.
"""
import json
import pathlib

from matplotlib.figure import Figure
from PIL import Image

from .conformal import render_mapped, render_original, w_to_pixel
from .exact import TC

WHITE = (255, 255, 255, 255)


def _draw_grid(ax, cmap, L, every, geom=None, mapped=True, color="#d62728", lw=0.6):
    for line in cmap.grid_lines(L, every):
        if mapped:
            px, py = w_to_pixel(cmap.forward(line), geom)
        else:
            px = (line.real - cmap.x0) * L
            py = (cmap.y0 + 1 - line.imag) * L
        ax.plot(px, py, color=color, lw=lw, alpha=0.9)


def save_pair_pngs(spins, cmap, out_prefix, meta=None, pixels_per_cell=1.5, supersample=None,
                   grid_every=None, max_side=4096):
    """Write <prefix>_original.png, <prefix>_mapped.png and <prefix>.json.

    The mapped PNG gives the least magnified cell ``pixels_per_cell`` pixels, capped at
    ``max_side`` pixels on the longer side (then supersampled so that no site is lost).
    """
    out_prefix = pathlib.Path(out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    L = spins.shape[0]
    orig = render_original(spins, cmap, background=WHITE)
    img, geom = render_mapped(spins, cmap, pixels_per_cell, supersample=supersample, max_side=max_side,
                              background=WHITE)
    Image.fromarray(orig).save(out_prefix.with_name(out_prefix.name + "_original.png"))
    Image.fromarray(img).save(out_prefix.with_name(out_prefix.name + "_mapped.png"))
    info = dict(sample=meta or {}, map=cmap.describe(), L=L,
                render=dict(pixels_per_cell_requested=pixels_per_cell, supersample=int(geom["supersample"]),
                            lookup="inverse map, nearest lattice site; "
                                   "sub-pixel cells area-averaged when supersample > 1",
                            up_color="white", down_color="black", outside="blank"),
                geometry={k: float(v) for k, v in geom.items()})
    (out_prefix.parent / (out_prefix.name + ".json")).write_text(json.dumps(info, indent=2))
    return info


def _row_axes(fig, row, n_rows, square_frac=0.66, top=0.94, bottom=0.01):
    """(square axes, mapped axes) for one row; the mapped panel spans the row height,
    the square is ``square_frac`` of it and vertically centred."""
    row_h = (top - bottom) / n_rows
    y0 = top - (row + 1) * row_h
    pad = 0.05 * row_h
    fan_h = row_h - 2 * pad
    ax_map = fig.add_axes([0.43, y0 + pad, 0.56, fan_h])
    sq_h = fan_h * square_frac
    ax_sq = fig.add_axes([0.02, y0 + pad + (fan_h - sq_h) / 2, 0.38, sq_h])
    for ax in (ax_sq, ax_map):
        ax.set_axis_off()
    return ax_sq, ax_map


def _mapped_pixels(fig, ax, dpi, oversample=2.0):
    """Pixel width to render the mapped picture at, for a 1:1 (or gently downsampled) display."""
    w_in = ax.get_position().width * fig.get_figwidth()
    h_in = ax.get_position().height * fig.get_figheight()
    return int(min(w_in, h_in) * dpi * oversample)


def _draw_row(fig, ax_sq, ax_map, spins, cmap, label, grid_every, dpi, map_title=True):
    L = spins.shape[0]
    ax_sq.imshow(render_original(spins, cmap, background=WHITE), interpolation="antialiased")
    if label:
        ax_sq.set_title(label, fontsize=15)
    if grid_every:
        _draw_grid(ax_sq, cmap, L, grid_every, mapped=False)
    px = _mapped_pixels(fig, ax_map, dpi)
    img, geom = render_mapped(spins, cmap, width=px, supersample=None, background=WHITE)
    ax_map.imshow(img, interpolation="antialiased")
    if grid_every:
        _draw_grid(ax_map, cmap, L, grid_every, geom=geom, mapped=True)
    if map_title:
        ax_map.set_title(cmap.formula_tex, fontsize=15)
    return geom


def pair_figure(spins, cmap, title=None, grid_every=None, dpi=200, figsize=(12, 6.5)):
    """One row: square sample -> f(z) -> mapped sample."""
    fig = Figure(figsize=figsize, dpi=dpi)
    ax_sq, ax_map = _row_axes(fig, 0, 1)
    _draw_row(fig, ax_sq, ax_map, spins, cmap, title, grid_every, dpi)
    fig.text(0.415, 0.5, r"$f(z)$" + "\n" + r"$\longrightarrow$", ha="center", va="center", fontsize=18)
    return fig


def comparison_figure(rows, cmap, grid_every=None, dpi=200, figsize=(12, 12)):
    """2 x 2 (or n x 2) figure: each row = (spins, label)."""
    fig = Figure(figsize=figsize, dpi=dpi)
    for k, (spins, label) in enumerate(rows):
        ax_sq, ax_map = _row_axes(fig, k, len(rows), top=0.95)
        _draw_row(fig, ax_sq, ax_map, spins, cmap, label, grid_every, dpi)
        fig.text(0.415, ax_map.get_position().y0 + ax_map.get_position().height / 2,
                 r"$f(z)$" + "\n" + r"$\longrightarrow$", ha="center", va="center", fontsize=16)
    fig.suptitle(f"Original square (L = {rows[0][0].shape[0]})  and  its conformal image  —  "
                 f"white/black = spin up/down, same map and display for every row", fontsize=13, y=0.985)
    return fig


def temperature_label(T):
    ratio = T / TC
    if abs(ratio - 1) < 1e-6:
        return r"$T = T_c$"
    return rf"$T = {ratio:.2f}\,T_c$"
