"""Exact results for the square-lattice Ising model, J = k_B = 1.

Infinite lattice (Onsager, Yang, McCoy-Wu): e(T), m(T), xi(T) and the critical two-point
function; finite L x M torus (Kaufman): partition function, energy, free energy.  The
infinite-lattice curves are references only: finite periodic lattices deviate smoothly
near Tc, and the demo always plots them separately from measured data.
"""
import numpy as np
from scipy.special import ellipk

#: Critical temperature 2 / ln(1 + sqrt 2) = 2.269185...
TC = 2.0 / np.log(1.0 + np.sqrt(2.0))
#: Critical coupling K_c = 1/T_c
KC = 1.0 / TC
#: Scaling dimension of the spin field: G(r) ~ r^{-2 Delta_sigma} = r^{-1/4} at Tc
DELTA_SIGMA = 0.125
ETA = 2 * DELTA_SIGMA  # = 1/4
#: Glaisher-Kinkelin constant
GLAISHER = 1.2824271291006226
#: Amplitude of the critical spin-spin function, <s_0 s_r> -> A r^(-1/4) for r >> 1 lattice
#: spacing in any direction: A = 2^(5/24) e^(1/4) GLAISHER^(-3) = 0.70338...
#: (Wu, McCoy, Tracy and Barouch, Phys. Rev. B 13, 316 (1976)).
SPIN_AMPLITUDE = 2 ** (5 / 24) * np.exp(0.25) * GLAISHER**-3


def energy_per_site(T):
    """Internal energy per site u(T) = <H>/N for the infinite lattice (Onsager).

    u = -coth(2K) [1 + (2/pi) (2 tanh^2 2K - 1) K(k)],  k = 2 sinh 2K / cosh^2 2K,
    with K(k) the complete elliptic integral of the first kind.  u(Tc) = -sqrt(2).
    """
    T = np.asarray(T, dtype=float)
    K = 1.0 / T
    s2 = np.sinh(2 * K)
    c2 = np.cosh(2 * K)
    k = 2 * s2 / c2**2
    m = np.clip(k * k, 0.0, 1.0)
    kappa = 2 * np.tanh(2 * K) ** 2 - 1
    with np.errstate(divide="ignore", invalid="ignore"):
        ek = ellipk(m)
        u = -(c2 / s2) * (1 + (2 / np.pi) * kappa * ek)
    # at k = 1 exactly (T = Tc) kappa = 0 and K(1) = inf -> 0 * inf; use the limit
    u = np.where(np.isfinite(u), u, -np.sqrt(2.0))
    return u


def magnetization(T):
    """Spontaneous magnetization m(T) = (1 - sinh^{-4} 2K)^{1/8} for T < Tc, else 0."""
    T = np.asarray(T, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = 1 - np.sinh(2.0 / T) ** (-4)
        m = np.where(x > 0, np.abs(x) ** 0.125, 0.0)
    return np.where(T < TC, m, 0.0)


def dual_coupling(K):
    """K* with tanh K* = exp(-2K), i.e. K* = -1/2 ln tanh K."""
    return -0.5 * np.log(np.tanh(K))


def correlation_length(T):
    """Exact 'true' correlation length along a lattice axis.

    T > Tc:  1/xi = 2 (K* - K)         (high-temperature phase)
    T < Tc:  1/xi = 4 (K - K*)         (ordered phase, connected function;
                                        the low-T amplitude is half the high-T one)
    Returns inf at Tc.
    """
    T = np.asarray(T, dtype=float)
    K = 1.0 / T
    Ks = dual_coupling(K)
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = np.where(T > TC, 2 * (Ks - K), 4 * (K - Ks))
        xi = np.where(inv > 0, 1.0 / inv, np.inf)
    return xi


def diagonal_correlation_tc(n):
    """Exact <s(0,0) s(n,n)> on the infinite lattice at T = Tc (McCoy and Wu, *The
    Two-Dimensional Ising Model*, 1973):

        (2/pi)^n  prod_{k=1}^{n-1} (1 - 1/(4k^2))^(k-n),

    i.e. 2/pi, 16/(3 pi^2), ... for n = 1, 2, ...  At large n it approaches
    SPIN_AMPLITUDE (n sqrt 2)^(-1/4), with a relative correction of about -1/(64 n^2).
    """
    n_arr = np.asarray(n, dtype=np.int64)
    if np.any(n_arr < 0):
        raise ValueError("n must be >= 0")
    out = np.empty(n_arr.shape)
    for idx, nn in np.ndenumerate(n_arr):
        k = np.arange(1, nn)
        out[idx] = np.exp(nn * np.log(2 / np.pi) + np.sum((k - nn) * np.log1p(-1.0 / (4.0 * k * k))))
    return out if out.ndim else float(out)


# ----------------------------------------------------------- finite torus (Kaufman)
def _log_torus_Z(K, L, M):
    """ln Z for an L x M torus (Kaufman 1949; see also Beale, PRL 76, 78 (1996)).

    Z = 1/2 (2 sinh 2K)^{LM/2} [Y1 + Y2 + Y3 + Y4],
    Y1 = prod_{r} 2 cosh(L g_{2r+1}/2), Y2 = prod_r 2 sinh(L g_{2r+1}/2),
    Y3 = prod_r 2 cosh(L g_{2r}/2),   Y4 = prod_r 2 sinh(L g_{2r}/2)   (r = 0..M-1),
    cosh g_l = cosh 2K coth 2K - cos(pi l / M), g_l >= 0 for l > 0, g_0 = 2K + ln tanh K.
    Y4 changes sign at Tc through g_0; everything is done in logs.
    """
    K = float(K)
    l = np.arange(2 * M)
    c = np.cosh(2 * K) / np.tanh(2 * K) - np.cos(np.pi * l / M)
    g = np.arccosh(np.maximum(c, 1.0))
    g[0] = 2 * K + np.log(np.tanh(K))
    x = L * g / 2

    def log2cosh(x):
        x = np.abs(x)
        return x + np.log1p(np.exp(-2 * x))

    def log2sinh_abs(x):
        x = np.abs(x)
        with np.errstate(divide="ignore"):
            return x + np.log1p(-np.exp(-2 * x))      # -inf where x = 0 (sinh 0 = 0)

    odd, even = x[1::2], x[0::2]
    lY1 = log2cosh(odd).sum()
    lY2 = log2sinh_abs(odd).sum()
    lY3 = log2cosh(even).sum()
    lY4 = log2sinh_abs(even).sum()
    sign4 = np.sign(x[0]) if x[0] != 0 else 0.0   # sign of sinh(L g_0 / 2); other even terms positive
    # sum = Y1 + Y2 + Y3 + sign4*|Y4| ;  Y3 >= |Y4| always (cosh >= |sinh|)
    lmax = max(lY1, lY2, lY3, lY4)
    total = np.exp(lY1 - lmax) + np.exp(lY2 - lmax) + np.exp(lY3 - lmax) + sign4 * np.exp(lY4 - lmax)
    return np.log(0.5) + 0.5 * L * M * np.log(2 * np.sinh(2 * K)) + lmax + np.log(total)


def torus_energy_per_site(T, L, M=None, h=1e-6):
    """Exact energy per site of the finite L x M periodic lattice at temperature T."""
    M = M or L
    K = 1.0 / float(T)
    d = (_log_torus_Z(K + h, L, M) - _log_torus_Z(K - h, L, M)) / (2 * h)
    return -d / (L * M)


def torus_free_energy_per_site(T, L, M=None):
    """Exact free energy per site f = -T ln Z / (L M) of the finite L x M periodic lattice."""
    M = M or L
    return -float(T) * _log_torus_Z(1.0 / float(T), L, M) / (L * M)
