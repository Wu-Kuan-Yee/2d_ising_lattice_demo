"""Conformal maps of the lattice region and nearest-neighbour rendering.

The L x L lattice is placed on a source region D of the complex plane (a unit square,
or the disc inscribed in it).  A map f: D -> f(D) is applied by *inverse* lookup:
every output pixel w is pulled back to z = f^{-1}(w) and painted with the spin of the
lattice site containing z.  No interpolation: the two spin values stay exactly two
colours, and the region outside f(D) is left blank.

All maps here are analytic, one-to-one on D and free of critical points in D, so
angles are preserved and the local magnification |f'(z)| is a smooth positive
function.  A picture made this way is a visual statement about local rescaling of a
*single* configuration; it is not a statistical test of conformal invariance.
"""
import numpy as np


# ---------------------------------------------------------------------- maps
class ConformalMap:
    name = "identity"
    formula = "w = z"
    formula_tex = r"$w = z$"

    #: bottom-left corner (x0, y0) of the unit square holding the lattice
    x0 = 0.0
    y0 = -0.5

    # lattice <-> plane -------------------------------------------------
    def lattice_to_z(self, i, j, L):
        """Centre of site (row i, column j); row 0 is the top row."""
        x = self.x0 + (np.asarray(j) + 0.5) / L
        y = self.y0 + 1.0 - (np.asarray(i) + 0.5) / L
        return x + 1j * y

    def z_to_lattice(self, z, L):
        j = np.floor((z.real - self.x0) * L).astype(np.int64)
        i = np.floor((self.y0 + 1.0 - z.imag) * L).astype(np.int64)
        return i, j

    def in_domain(self, z):
        return ((z.real >= self.x0) & (z.real <= self.x0 + 1) &
                (z.imag >= self.y0) & (z.imag <= self.y0 + 1))

    def domain_boundary(self, n=400):
        """Closed polyline (counter-clockwise) around D."""
        t = np.linspace(0, 1, n, endpoint=False)
        x0, y0 = self.x0, self.y0
        bottom = (x0 + t) + 1j * y0
        right = (x0 + 1) + 1j * (y0 + t)
        top = (x0 + 1 - t) + 1j * (y0 + 1)
        left = x0 + 1j * (y0 + 1 - t)
        return np.concatenate([bottom, right, top, left, bottom[:1]])

    def grid_lines(self, L, every, n=200):
        """Lattice lines (every ``every`` sites) as polylines in the z plane."""
        lines = []
        t = np.linspace(0, 1, n)
        for k in range(0, L + 1, every):
            c = k / L
            lines.append((self.x0 + c) + 1j * (self.y0 + t))          # vertical line
            lines.append((self.x0 + t) + 1j * (self.y0 + 1 - c))      # horizontal line
        return lines

    # map --------------------------------------------------------------
    def forward(self, z):
        return z

    def inverse(self, w):
        return w

    def magnification(self, z):
        return np.ones_like(np.asarray(z, dtype=float).real)

    def params(self):
        return {}

    def describe(self):
        return dict(name=self.name, formula=self.formula, params=self.params(),
                    domain=self.domain_description())

    def domain_description(self):
        return f"square [{self.x0:g}, {self.x0 + 1:g}] x [{self.y0:g}, {self.y0 + 1:g}]"

    def validate(self):
        return True


class PowerMap(ConformalMap):
    """w = z^p on the square [a, a+1] x [-1/2, 1/2], a > 0.

    For p = 2 the inner edge bends inward and the outer edge becomes a wide arc;
    |f'| = p |z|^(p-1) grows with the distance from the origin (a factor 3.2 across the
    default square a = 1/2).  The map is one-to-one as long as p * atan(1/(2a)) < pi.
    """
    name = "power"

    def __init__(self, a=0.5, p=2.0):
        self.a = float(a)
        self.p = float(p)
        self.x0 = self.a
        self.y0 = -0.5
        self.formula = f"w = z^{self.p:g}"
        self.formula_tex = rf"$w = z^{{{self.p:g}}}$"

    def forward(self, z):
        return z ** self.p

    def inverse(self, w):
        return w ** (1.0 / self.p)

    def magnification(self, z):
        return self.p * np.abs(z) ** (self.p - 1)

    def params(self):
        return dict(a=self.a, p=self.p)

    def validate(self):
        if self.a <= 0:
            raise ValueError("a must be > 0 (origin is a critical point of z^p)")
        if self.p * np.arctan(0.5 / self.a) >= np.pi:
            raise ValueError("p * atan(1/(2a)) must be < pi for the map to be one-to-one")
        return True


class ExpMap(ConformalMap):
    """w = exp(s z) on the square [0, 1] x [-1/2, 1/2]: an annular sector.

    Radial magnification e^{s x} varies by e^s across the square; one-to-one for s < 2 pi.
    """
    name = "exp"

    def __init__(self, s=2.0):
        self.s = float(s)
        self.x0 = 0.0
        self.y0 = -0.5
        self.formula = f"w = exp({self.s:g} z)"
        self.formula_tex = rf"$w = e^{{{self.s:g}\,z}}$"

    def forward(self, z):
        return np.exp(self.s * z)

    def inverse(self, w):
        return np.log(w.astype(np.complex128)) / self.s

    def magnification(self, z):
        return self.s * np.exp(self.s * np.asarray(z).real)

    def params(self):
        return dict(s=self.s)

    def validate(self):
        if not (0 < self.s < 2 * np.pi):
            raise ValueError("s must be in (0, 2 pi)")
        return True


class MobiusDiscMap(ConformalMap):
    """Disc automorphism w = (zeta - c) / (1 - conj(c) zeta), zeta = 2 z.

    The lattice sits on the square [-1/2, 1/2]^2 and only the inscribed disc |z| <= 1/2
    is used, so both panels are discs.  |c| < 1 sets how strongly the centre is
    displaced; magnification (1-|c|^2)/|1 - conj(c) zeta|^2.
    """
    name = "mobius"

    def __init__(self, c=0.5 + 0.0j):
        self.c = complex(c)
        self.x0 = -0.5
        self.y0 = -0.5
        self.formula = "w = (zeta - c)/(1 - conj(c) zeta),  zeta = 2 z"
        self.formula_tex = r"$w = (\zeta - c)/(1 - \bar c\,\zeta),\ \zeta = 2z$"

    def forward(self, z):
        zeta = 2 * z
        return (zeta - self.c) / (1 - np.conj(self.c) * zeta)

    def inverse(self, w):
        zeta = (w + self.c) / (1 + np.conj(self.c) * w)
        return zeta / 2

    def magnification(self, z):
        zeta = 2 * z
        return 2 * (1 - abs(self.c) ** 2) / np.abs(1 - np.conj(self.c) * zeta) ** 2

    def in_domain(self, z):
        return np.abs(z) <= 0.5

    def domain_boundary(self, n=800):
        t = np.linspace(0, 2 * np.pi, n + 1)
        return 0.5 * np.exp(1j * t)

    def params(self):
        return dict(c_re=self.c.real, c_im=self.c.imag)

    def domain_description(self):
        return "disc |z| <= 1/2 inscribed in the square [-1/2, 1/2]^2"

    def validate(self):
        if abs(self.c) >= 1:
            raise ValueError("|c| must be < 1")
        return True


class InversionMap(ConformalMap):
    """Möbius map w = 1/(z0 - z) on the square [-1/2, 1/2]^2 with a real pole z0 = 1/2 + d, d > 0.

    This is the map behind the classic "square -> notched half-disc" pictures of critical
    Ising configurations (d = 1/2, i.e. z0 = 1): every edge of the square becomes a
    circular arc through w = 0 (the image of infinity).
    The right edge x = 1/2 maps to the circle of radius 1/(2d) centred at 1/(2d), the
    left edge to the small circle of radius 1/(2(1+d)) centred at 1/(2(1+d)) (the notch),
    the top and bottom edges to the unit circles centred at +-i.  |f'| = 1/|z0 - z|^2
    runs from 1/((1+d)^2 + 1/4) at the far corners to 1/d^2 at the middle of the right
    edge; for d = 1/2 that is a ratio of 10.  Always one-to-one.
    """
    name = "inversion"

    def __init__(self, d=0.5):
        self.d = float(d)
        self.z0 = 0.5 + self.d
        self.x0 = -0.5
        self.y0 = -0.5
        self.formula = f"w = 1/(z0 - z),  z0 = {self.z0:g}"
        self.formula_tex = rf"$w = 1/(z_0 - z),\ z_0 = {self.z0:g}$"

    def forward(self, z):
        return 1.0 / (self.z0 - z)

    def inverse(self, w):
        with np.errstate(divide="ignore", invalid="ignore"):
            return self.z0 - 1.0 / w

    def magnification(self, z):
        return 1.0 / np.abs(self.z0 - z) ** 2

    def params(self):
        return dict(d=self.d)

    def validate(self):
        if self.d <= 0:
            raise ValueError("d must be > 0 (the pole has to lie outside the square)")
        return True


MAPS = {"inversion": InversionMap, "power": PowerMap, "exp": ExpMap, "mobius": MobiusDiscMap}


def make_map(name, **params):
    if name not in MAPS:
        raise KeyError(f"unknown map {name!r}; choose from {list(MAPS)}")
    if name == "mobius":
        c = complex(params.get("c_re", 0.5), params.get("c_im", 0.0))
        m = MobiusDiscMap(c)
    else:
        m = MAPS[name](**params)
    m.validate()
    return m


# ----------------------------------------------------------------- rendering
def image_geometry(cmap, L, pixels_per_cell=1.5, width=None, pad=0.0, max_side=None):
    """Bounding box of f(D) and the pixel scale.

    With ``width`` unset the scale is chosen so that the *least* magnified lattice
    cell still covers ``pixels_per_cell`` output pixels (|f'| attains its minimum on
    the boundary of D since f' has no zeros inside).  With exactly 1 pixel per cell a
    sheared cell can miss every pixel centre; 1.25 or more paints every site.  If the
    resulting image would exceed ``max_side`` pixels on its longer side it is scaled
    down (``cell_px_min`` then drops below ``pixels_per_cell`` and the renderer
    compensates by supersampling).
    """
    zb = cmap.domain_boundary(2000)
    wb = cmap.forward(zb)
    umin, umax = wb.real.min() - pad, wb.real.max() + pad
    vmin, vmax = wb.imag.min() - pad, wb.imag.max() + pad
    mag = cmap.magnification(zb)
    mag_min, mag_max = float(mag.min()), float(mag.max())
    if width is None:
        ppu = pixels_per_cell * L / mag_min
    else:
        ppu = width / (umax - umin)
    W = int(np.ceil((umax - umin) * ppu))
    H = int(np.ceil((vmax - vmin) * ppu))
    if max_side is not None and max(W, H) > max_side:
        ppu *= max_side / max(W, H)
        W = int(np.ceil((umax - umin) * ppu))
        H = int(np.ceil((vmax - vmin) * ppu))
    return dict(umin=umin, umax=umax, vmin=vmin, vmax=vmax, ppu=ppu, width=W, height=H,
                mag_min=mag_min, mag_max=mag_max,
                cell_px_min=ppu * mag_min / L, cell_px_max=ppu * mag_max / L)


def w_to_pixel(w, geom):
    """Plane -> pixel coordinates (x right, y down), for drawing overlays."""
    px = (w.real - geom["umin"]) * geom["ppu"]
    py = (geom["vmax"] - w.imag) * geom["ppu"]
    return px, py


def auto_supersample(geom, target=1.25, cap=4):
    """Smallest s such that the s x s sub-pixel grid still resolves the least magnified cell."""
    return int(np.clip(np.ceil(target / max(geom["cell_px_min"], 1e-9)), 1, cap))


def render_mapped(spins, cmap, pixels_per_cell=1.5, width=None, supersample=None, max_side=4096,
                  up_color=(255, 255, 255), down_color=(0, 0, 0), background=(255, 255, 255, 0),
                  band_elements=4_000_000):
    """RGBA image of f(D) painted with the spins by inverse nearest-neighbour lookup.

    ``supersample`` = s averages an s x s grid of sub-pixels (area sampling: where the
    map shrinks cells below one pixel the picture turns grey instead of aliasing);
    ``None`` picks s automatically from the least magnified cell (1 when every cell
    already covers >= 1.25 px, so the picture stays strictly two-coloured).  Pixels are
    processed in row bands to bound memory.
    """
    spins = np.asarray(spins, dtype=np.int8)
    L = spins.shape[0]
    geom = image_geometry(cmap, L, pixels_per_cell, width, max_side=max_side)
    s = auto_supersample(geom) if supersample is None else max(1, int(supersample))
    W, H = geom["width"], geom["height"]
    ppu = geom["ppu"] * s
    u = geom["umin"] + (np.arange(W * s) + 0.5) / ppu
    bg = np.array(background, dtype=np.float64)
    upc = np.array(list(up_color) + [255], dtype=np.float64)
    downc = np.array(list(down_color) + [255], dtype=np.float64)
    out = np.empty((H, W, 4), dtype=np.uint8)
    rows_per_band = max(1, band_elements // (W * s * s))
    z00 = cmap.lattice_to_z(0, 0, L)
    for r0 in range(0, H, rows_per_band):
        r1 = min(H, r0 + rows_per_band)
        v = geom["vmax"] - (np.arange(r0 * s, r1 * s) + 0.5) / ppu
        w = u[None, :] + 1j * v[:, None]
        with np.errstate(all="ignore"):
            z = cmap.inverse(w)
        inside = np.isfinite(z)
        inside &= cmap.in_domain(np.where(inside, z, z00))
        i, j = cmap.z_to_lattice(np.where(inside, z, z00), L)
        np.clip(i, 0, L - 1, out=i)
        np.clip(j, 0, L - 1, out=j)
        val = spins[i, j]
        band = np.empty(((r1 - r0) * s, W * s, 4), dtype=np.float64)
        band[...] = bg
        up = inside & (val > 0)
        down = inside & (val < 0)
        band[up] = upc
        band[down] = downc
        if s > 1:
            band = band.reshape(r1 - r0, s, W, s, 4).mean(axis=(1, 3))
        out[r0:r1] = np.clip(np.rint(band), 0, 255).astype(np.uint8)
    geom = dict(geom, supersample=s)
    return out, geom


def render_original(spins, cmap=None, scale=1, up_color=(255, 255, 255), down_color=(0, 0, 0),
                    background=(255, 255, 255, 0)):
    """RGBA image of the untransformed lattice (each site -> scale x scale pixels).
    For a disc-domain map the corners outside the disc are blank."""
    spins = np.asarray(spins, dtype=np.int8)
    L = spins.shape[0]
    img = np.empty((L, L, 4), dtype=np.uint8)
    img[...] = np.array(background, dtype=np.uint8)
    inside = np.ones((L, L), dtype=bool)
    if cmap is not None:
        ii, jj = np.meshgrid(np.arange(L), np.arange(L), indexing="ij")
        inside = cmap.in_domain(cmap.lattice_to_z(ii, jj, L))
    up = inside & (spins > 0)
    down = inside & (spins < 0)
    img[up, :3] = up_color; img[up, 3] = 255
    img[down, :3] = down_color; img[down, 3] = 255
    if scale > 1:
        img = np.repeat(np.repeat(img, scale, axis=0), scale, axis=1)
    return img


def magnification_field(cmap, L):
    """|f'| at every lattice site (for colour overlays / diagnostics)."""
    ii, jj = np.meshgrid(np.arange(L), np.arange(L), indexing="ij")
    return cmap.magnification(cmap.lattice_to_z(ii, jj, L))
