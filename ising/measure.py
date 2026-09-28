"""Measurements on equilibrium configurations at chosen positions: two- and three-point functions with
error bars, and a plotter for configurations and their images under a conformal map.

Positions are complex numbers z = x + i y in lattice units, x to the right and y up, with the origin on
the site at the middle of the lattice.  Site (i, j) (row i, column j of the spin array, row 0 on top) sits at

    x = j - M // 2,    y = L // 2 - i        (L rows, M columns),

so every site has integer coordinates.

Correlation functions are ensemble averages, estimated by the average over the sampled configurations.
Their statistical errors come from blocks of consecutive configurations: the estimate itself is the plain
average over all configurations; the blocks only give the error bar.

    from ising.measure import critical_configs, pair_correlation, triple_correlation, draw
"""
import numpy as np

from .correlation import energy_field
from .exact import TC
from .sampler import IsingSampler


# ------------------------------------------------------------------ configurations and coordinates
def critical_configs(L, n, M=None, T=TC, seed=0, n_equil=200, interval=1):
    """Yield ``n`` equilibrium configurations (int8 arrays of shape (L, M), M = L by default) of the periodic
    lattice at temperature ``T`` (default Tc), ``interval`` equivalent sweeps apart.  Wolff updates from the
    ordered state, ``n_equil`` equivalent sweeps of equilibration.  The same seed gives the same sequence."""
    s = IsingSampler(L=L, M=M, T=T, algorithm="wolff", init="up", seed=seed)
    s.equilibrate(n_equil)
    k = max(1, int(round(interval * s.units_per_sweep())))       # fixed before sampling starts
    for _ in range(int(n)):
        s.update(k)
        yield s.spins.copy()


def site_z(shape):
    """Positions z of all sites of an array of the given shape (L, M)."""
    L, M = shape
    i, j = np.meshgrid(np.arange(L), np.arange(M), indexing="ij")
    return (j - M // 2) + 1j * (L // 2 - i)


def nearest_site(z, shape):
    """Row and column (i, j) of the site nearest to each position z, and the (integer) position of that site."""
    L, M = shape
    z = np.asarray(z, dtype=complex)
    x = np.floor(z.real + 0.5).astype(np.int64)
    y = np.floor(z.imag + 0.5).astype(np.int64)
    return L // 2 - y, x + M // 2, x + 1j * y


def draw(ax, spins, f=None, up="#2b2b2b", down="#f4f3ef"):
    """Draw a configuration on a matplotlib axis: every site is a square cell.  With a map ``f`` (a function
    of complex z, applied elementwise) every cell is drawn at its image, i.e. the corners of the cells are
    moved by f; this is the transformed configuration s'(w) = s(f^-1(w))."""
    from matplotlib.colors import ListedColormap
    L, M = spins.shape
    i, j = np.meshgrid(np.arange(L + 1), np.arange(M + 1), indexing="ij")
    corners = (j - M // 2 - 0.5) + 1j * (L // 2 - i + 0.5)
    w = corners if f is None else f(corners)
    ax.pcolormesh(w.real, w.imag, spins, cmap=ListedColormap([down, up]), vmin=-1, vmax=1,
                  shading="flat", rasterized=True)
    ax.set_aspect("equal")
    return ax


# ------------------------------------------------------------------ correlation functions
def _blocks(values, n_blocks):
    """Plain mean over the first axis, and the error from n_blocks blocks of consecutive rows."""
    values = np.asarray(values, dtype=float)
    mean = values.mean(axis=0)
    B = min(int(n_blocks), len(values))
    if B < 2:
        return mean, np.full(mean.shape, np.nan), None
    per = len(values) // B
    blocks = values[: B * per].reshape(B, per, *values.shape[1:]).mean(axis=1)
    return mean, blocks.std(axis=0, ddof=1) / np.sqrt(B), blocks


def pair_correlation(configs, z1, z2, copies=0, n_blocks=20):
    """The two-point function G(z1, z2) = <s(z1) s(z2)> for each pair of positions (in zero field <s> = 0, so it is
    also the connected function).

    ``z1``, ``z2``: arrays of the same shape; each position is taken at its nearest site.  The estimate is
    the average of s(z1) s(z2) over all configurations.  ``copies`` = c > 0 also averages over the pair
    translated as a whole by every lattice vector in [-c, c]^2 (on the periodic lattice translations are
    exact symmetries, so this estimates the same number with less noise).

    Returns dict(G, err, z1, z2): the estimates, their errors, and the positions of the sites actually used.
    """
    z1 = np.asarray(z1, dtype=complex)
    z2 = np.asarray(z2, dtype=complex)
    vals, shape = [], None
    for s in configs:
        if shape is None:
            shape = s.shape
            i1, j1, zs1 = nearest_site(z1.ravel(), shape)
            i2, j2, zs2 = nearest_site(z2.ravel(), shape)
            d = np.arange(-copies, copies + 1)
            di, dj = (v.ravel() for v in np.meshgrid(d, d, indexing="ij"))
            L, M = shape
            r1, c1 = (i1[:, None] + di) % L, (j1[:, None] + dj) % M
            r2, c2 = (i2[:, None] + di) % L, (j2[:, None] + dj) % M
        vals.append(np.mean(s[r1, c1] * s[r2, c2], axis=1))
    G, err, _ = _blocks(vals, n_blocks)
    return dict(G=G.reshape(z1.shape), err=err.reshape(z1.shape), z1=zs1.reshape(z1.shape),
                z2=zs2.reshape(z2.shape))


def triple_correlation(configs, z2, z3, n_blocks=20):
    """The three-point function <s(0) s(z2) e(z3)>_c with the lattice energy e(x) = (1/4) s(x) (sum of its four
    neighbours), averaged over all positions of the triangle (z1 at every site) and over the configurations.

    ``z3``: an array of positions of the third point; ``z2``: the second spin, one position for all triangles or
    an array of the same shape as ``z3`` (the first spin is at 0).  Each position is taken at its nearest site.
    Connected part: <s s e> - <s s><e>.

    Returns dict(G3, G3_err, G2, G2_err, R, R_err, z2, z3) per triangle, with G2 = <s(0) s(z2)>, R = G3 / G2 and
    the positions of the sites actually used.  Errors from a jackknife over blocks of consecutive configurations.
    """
    z3 = np.asarray(z3, dtype=complex)
    z2 = np.broadcast_to(np.asarray(z2, dtype=complex), z3.shape)
    Y, P, E, shape = [], [], [], None
    for s in configs:
        if shape is None:
            shape = s.shape
            _, _, zs2 = nearest_site(z2.ravel(), shape)                 # integer displacements from z1 = 0
            _, _, zs3 = nearest_site(z3.ravel(), shape)
            pairs = sorted(set(zs2.tolist()), key=lambda v: (v.real, v.imag))
            which = np.array([pairs.index(v) for v in zs2.tolist()])

            def shift(v):                                              # (rows, columns); y up = row index down
                return (-int(round(v.imag)), int(round(v.real)))
        sf = s.astype(np.float64)
        e = energy_field(sf)
        prods = [sf * np.roll(sf, [-d for d in shift(v)], axis=(0, 1)) for v in pairs]
        Y.append([np.mean(prods[k] * np.roll(e, [-d for d in shift(b)], axis=(0, 1)))
                  for k, b in zip(which, zs3, strict=True)])
        P.append([prods[k].mean() for k in which])
        E.append(e.mean())
    Y, P, E = np.asarray(Y), np.asarray(P), np.asarray(E)

    def derived(y, p, e):                  # averages -> (G3, G2, R)
        g3 = y - p * e
        return g3, p, g3 / p

    G3, G2, R = derived(Y.mean(axis=0), P.mean(axis=0), E.mean())       # the plain averages over all configurations
    B = min(int(n_blocks), len(E))                                      # blocks only for the errors
    per = len(E) // B
    Yb, Pb, Eb = (x[: B * per].reshape(B, per, *x.shape[1:]).mean(axis=1) for x in (Y, P, E))
    jk = [derived(*((xb.sum(axis=0) - xb[k]) / (B - 1) for xb in (Yb, Pb, Eb))) for k in range(B)]

    def jk_err(k):
        v = np.array([x[k] for x in jk])
        return np.sqrt((B - 1) / B * np.sum((v - v.mean(axis=0)) ** 2, axis=0))

    sh = z3.shape
    return dict(G3=G3.reshape(sh), G3_err=jk_err(0).reshape(sh), G2=G2.reshape(sh), G2_err=jk_err(1).reshape(sh),
                R=R.reshape(sh), R_err=jk_err(2).reshape(sh), z2=zs2.reshape(sh), z3=zs3.reshape(sh))
