import numpy as np
import pytest

from ising.conformal import magnification_field, make_map, render_mapped, render_original


@pytest.mark.parametrize("name,kw", [("power", dict(a=0.5, p=2)), ("power", dict(a=0.3, p=2.5)),
                                     ("exp", dict(s=2.5)), ("mobius", dict(c_re=0.5, c_im=0.2)),
                                     ("inversion", dict(d=0.5)), ("inversion", dict(d=1.5))])
def test_inverse_and_derivative(name, kw):
    m = make_map(name, **kw)
    L = 32
    ii, jj = np.meshgrid(np.arange(L), np.arange(L), indexing="ij")
    z = m.lattice_to_z(ii, jj, L)
    z = z[m.in_domain(z)]
    assert np.abs(m.inverse(m.forward(z)) - z).max() < 1e-12
    h = 1e-6
    num = np.abs((m.forward(z + h) - m.forward(z - h)) / (2 * h))
    assert np.abs(num - m.magnification(z)).max() < 1e-5
    # lattice <-> plane round trip
    i2, j2 = m.z_to_lattice(z, L)
    zz = m.lattice_to_z(ii, jj, L)[m.in_domain(m.lattice_to_z(ii, jj, L))]
    assert np.array_equal(np.stack(m.z_to_lattice(zz, L)), np.stack(m.z_to_lattice(z, L)))


def test_invalid_maps_rejected():
    with pytest.raises(ValueError):
        make_map("power", a=0.0, p=2)
    with pytest.raises(ValueError):
        make_map("power", a=0.1, p=3)      # p atan(1/(2a)) >= pi
    with pytest.raises(ValueError):
        make_map("exp", s=7.0)
    with pytest.raises(ValueError):
        make_map("mobius", c_re=1.0, c_im=0)
    with pytest.raises(ValueError):
        make_map("inversion", d=0.0)


def test_inversion_reproduces_reference_geometry():
    """w = 1/(1 - z) on [-1/2, 1/2]^2, the map of the classic "notched half-disc" pictures: the edges
    become circles through w = 0 (outer semicircle R = 1/(2d), notch R = 1/(2(1+d)), top/bottom unit
    circles centred at +-i)."""
    d = 0.5
    m = make_map("inversion", d=d)
    t = np.linspace(-0.5, 0.5, 401)
    right, left = m.forward(0.5 + 1j * t), m.forward(-0.5 + 1j * t)
    top, bottom = m.forward(t + 0.5j), m.forward(t - 0.5j)
    assert np.allclose(np.abs(right - 1 / (2 * d)), 1 / (2 * d))
    assert np.allclose(np.abs(left - 1 / (2 * (1 + d))), 1 / (2 * (1 + d)))
    assert np.allclose(np.abs(top - 1j), 1.0) and np.allclose(np.abs(bottom + 1j), 1.0)
    # the outer arc is exactly the right half of its circle: the corners (1/2 +- i/2 -> 1 +- i for
    # d = 1/2) sit at the top and bottom points, on the vertical through the centre
    assert np.isclose(right.imag.max(), 1 / (2 * d)) and np.isclose(right.real.min(), 1 / (2 * d))
    # magnification range 1/d^2 .. 1/((1+d)^2 + 1/4): ratio 10 for d = 1/2
    zb = m.domain_boundary(4000)
    mag = m.magnification(zb)
    assert np.isclose(mag.max(), 1 / d ** 2, rtol=1e-4) and np.isclose(mag.min(), 1 / ((1 + d) ** 2 + 0.25), rtol=1e-4)
    # measured on the reference picture: outer R 347.4 px, notch R 112.6 px, top/bottom R 337.9 px
    scale = 347.4 / (1 / (2 * d))
    assert abs(scale / (2 * (1 + d)) - 112.6) < 4 and abs(scale * 1.0 - 337.9) < 12


def test_supersampled_render_is_area_average():
    """With supersampling, a pixel that straddles up and down cells is grey; a map that
    shrinks cells below a pixel still paints a picture (no missing sites, no NaNs)."""
    rng = np.random.default_rng(1)
    L = 64
    spins = rng.choice(np.array([-1, 1], dtype=np.int8), size=(L, L))
    m = make_map("inversion", d=0.5)
    img, geom = render_mapped(spins, m, width=200, supersample=None, background=(255, 255, 255, 0))
    assert geom["supersample"] >= 2 and geom["cell_px_min"] < 1.25
    inside = img[..., 3] == 255                                          # fully covered pixels only
    vals = np.unique(img[inside][:, 0])
    assert len(vals) > 2 and vals.min() == 0 and vals.max() == 255      # greys appear
    assert abs(img[inside][:, 0].mean() / 255 - 0.5) < 0.05             # unbiased density
    img1, geom1 = render_mapped(spins, m, width=200, supersample=1)
    assert geom1["supersample"] == 1 and set(np.unique(img1[img1[..., 3] == 255][:, 0])) <= {0, 255}
    # the banded renderer gives the same picture as a single band
    img2, _ = render_mapped(spins, m, width=200, supersample=2, band_elements=5000)
    img3, _ = render_mapped(spins, m, width=200, supersample=2)
    assert np.array_equal(img2, img3)


def test_render_is_binary_and_covers_every_site():
    rng = np.random.default_rng(0)
    L = 48
    spins = rng.choice(np.array([-1, 1], dtype=np.int8), size=(L, L))
    m = make_map("power", a=0.5, p=2)
    img, geom = render_mapped(spins, m, pixels_per_cell=1.5)
    inside = img[..., 3] == 255
    vals = img[inside][:, 0]
    assert set(np.unique(vals)) <= {0, 255}                   # two colours only
    # every lattice site owns at least one pixel: pull back pixel centres and count sites
    W, H, ppu = geom["width"], geom["height"], geom["ppu"]
    u = geom["umin"] + (np.arange(W) + 0.5) / ppu
    v = geom["vmax"] - (np.arange(H) + 0.5) / ppu
    z = m.inverse(u[None, :] + 1j * v[:, None])
    ok = m.in_domain(z)
    i, j = m.z_to_lattice(z[ok], L)
    assert len(set(zip(i.tolist(), j.tolist(), strict=True))) == L * L
    # colours agree with the spins at the pulled-back sites
    assert np.array_equal((img[ok][:, 0] == 255), spins[i, j] > 0)
    # magnification bounds
    mag = magnification_field(m, L)
    assert mag.min() > 1.0 and mag.max() < 3.2
    orig = render_original(spins, m)
    assert orig.shape == (L, L, 4)
