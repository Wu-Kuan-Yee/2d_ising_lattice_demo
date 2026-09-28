"""Two-point functions from raw spin samples.

For one configuration the spatial average

    C(r) = (1/N) sum_x s(x) s(x + r)

is computed with FFTs.  The *connected* correlation function used in the demo is

    G(r) = <C(r)> - M^2,

where the sample average <.> runs over equilibrium samples and M is the ensemble
average of m (``subtract='mean'``, the natural choice for T >= Tc where M = 0) or of
|m| (``subtract='abs'``, a pure-phase convention for T < Tc on a finite lattice where
the two ordered states are both visited).  Nothing is subtracted per frame.

Errors: samples along a Markov chain are correlated.  Consecutive samples are grouped
into blocks of about 2 tau_int (tau_int estimated from the m^2 series), then a
jackknife over blocks gives the error of the non-linear estimator G and of fitted
exponents / correlation lengths.
"""
import numpy as np

from .exact import TC, correlation_length

#: relative distance from Tc below which T counts as critical when choosing conventions
TC_RTOL = 5e-4


# --------------------------------------------------------------- single sample
def two_point_2d(spins, periodic=True):
    """Full 2D array C[dy, dx] = (1/N) sum_x s(x) s(x+d) (periodic) or the
    overlap-normalised open-boundary analogue (free), d in [0, L/2] each axis."""
    s = np.asarray(spins, dtype=np.float64)
    L, M = s.shape
    if periodic:
        F = np.fft.rfft2(s)
        C = np.fft.irfft2(F * np.conj(F), s=s.shape) / (L * M)
        return C
    # free boundaries: zero-pad to avoid wrap-around, normalise by pair counts
    F = np.fft.rfft2(s, s=(2 * L, 2 * M))
    C = np.fft.irfft2(F * np.conj(F), s=(2 * L, 2 * M))
    ones = np.ones_like(s)
    Fo = np.fft.rfft2(ones, s=(2 * L, 2 * M))
    cnt = np.fft.irfft2(Fo * np.conj(Fo), s=(2 * L, 2 * M))
    C = C[:L, :M] / np.maximum(cnt[:L, :M], 1e-9)
    return C


def axis_profile(C2d, periodic=True):
    """Average of C along the two lattice axes: r = 0 .. L/2 (periodic) or L-1 (free)."""
    L = C2d.shape[0]
    rmax = L // 2 if periodic else L - 1
    r = np.arange(rmax + 1)
    return r, 0.5 * (C2d[r, 0] + C2d[0, r])


def diagonal_profile(C2d, periodic=True):
    """C along the lattice diagonals at displacement (n, n): n = 0 .. L/2 (periodic,
    both diagonals averaged) or L-1 (free, main diagonal).  The distance is n sqrt 2."""
    L = C2d.shape[0]
    if periodic:
        n = np.arange(L // 2 + 1)
        return n, 0.5 * (C2d[n, n] + C2d[n, (-n) % L])
    n = np.arange(L)
    return n, C2d[n, n]


def radial_profile(C2d, periodic=True, dr=1.0, rmax=None):
    """Circularly averaged C(|d|) over all displacement vectors (minimum image)."""
    L, M = C2d.shape
    dy = np.arange(L)
    dx = np.arange(M)
    if periodic:                       # minimum-image displacements
        dy = np.where(dy > L // 2, dy - L, dy)
        dx = np.where(dx > M // 2, dx - M, dx)
    R = np.sqrt(dy[:, None] ** 2 + dx[None, :] ** 2)
    if rmax is None:
        rmax = L // 2
    sel = R <= rmax
    bins = np.floor(R[sel] / dr + 0.5).astype(int)
    sums = np.bincount(bins, weights=C2d[sel])
    cnts = np.bincount(bins)
    rr = np.arange(len(sums)) * dr
    with np.errstate(invalid="ignore", divide="ignore"):
        prof = sums / cnts
    good = cnts > 0
    return rr[good], prof[good]


# ------------------------------------------------------- accumulation + errors
def integrated_autocorrelation_time(x, max_lag=None):
    """tau_int of a scalar series with the standard self-consistent window
    (Sokal): sum until lag >= 6 tau.  Returns 0.5 for uncorrelated data."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 4:
        return 0.5
    x = x - x.mean()
    var = np.dot(x, x) / n
    if var == 0:
        return 0.5
    if max_lag is None:
        max_lag = min(n // 4, 2000)
    f = np.fft.rfft(x, n=2 * n)
    acf = np.fft.irfft(f * np.conj(f))[: max_lag + 1] / (n * var)
    tau = 0.5
    for t in range(1, max_lag + 1):
        tau += acf[t]
        if t >= 6 * tau:
            break
    return max(tau, 0.5)


class CorrelationAccumulator:
    """Collects per-sample axis profiles C_i(r) and magnetizations m_i (and, with
    ``diagonal=True``, the diagonal profiles C_i(n, n))."""

    def __init__(self, L, periodic=True, diagonal=False):
        self.L = int(L)
        self.periodic = bool(periodic)
        self.diagonal = bool(diagonal)
        self.r, _ = axis_profile(np.zeros((L, L)), periodic)
        self.reset()

    def add(self, spins, energy_per_site=None):
        C = two_point_2d(spins, self.periodic)
        _, prof = axis_profile(C, self.periodic)
        self.profiles.append(prof)
        if self.diagonal:
            self.diagonals.append(diagonal_profile(C, self.periodic)[1])
        self.mags.append(float(np.mean(spins)))
        self.energies.append(energy_per_site)
        self.n += 1

    def reset(self):
        self.profiles, self.diagonals, self.mags, self.energies, self.n = [], [], [], [], 0

    # ---- estimators
    def blocks(self, block_size=None):
        P = np.asarray(self.profiles)
        m = np.asarray(self.mags)
        n = len(m)
        if n == 0:
            return None
        if block_size is None:
            tau = integrated_autocorrelation_time(m * m)
            block_size = int(max(1, np.ceil(2 * tau)))
        nb = max(1, n // block_size)
        use = nb * block_size
        Pb = P[:use].reshape(nb, block_size, -1).mean(axis=1)
        mb = m[:use].reshape(nb, block_size).mean(axis=1)
        mabs_b = np.abs(m[:use]).reshape(nb, block_size).mean(axis=1)
        return dict(P=Pb, m=mb, mabs=mabs_b, block_size=block_size, n_blocks=nb, n_samples=n)

    def result(self, subtract="mean", block_size=None):
        """G(r) with jackknife errors over blocks.  ``subtract`` in {'mean','abs','none'}."""
        b = self.blocks(block_size)
        if b is None:
            return None
        Pb, mb, mab, nb = b["P"], b["m"], b["mabs"], b["n_blocks"]
        Craw = Pb.mean(axis=0)
        if subtract == "mean":
            const = mb.mean() ** 2
        elif subtract == "abs":
            const = mab.mean() ** 2
        else:
            const = 0.0
        G = Craw - const
        if nb >= 2:
            # jackknife
            Psum, msum, masum = Pb.sum(axis=0), mb.sum(), mab.sum()
            Gj = np.empty_like(Pb)
            for k in range(nb):
                Pk = (Psum - Pb[k]) / (nb - 1)
                if subtract == "mean":
                    ck = ((msum - mb[k]) / (nb - 1)) ** 2
                elif subtract == "abs":
                    ck = ((masum - mab[k]) / (nb - 1)) ** 2
                else:
                    ck = 0.0
                Gj[k] = Pk - ck
            err = np.sqrt((nb - 1) / nb * ((Gj - Gj.mean(axis=0)) ** 2).sum(axis=0))
        else:
            Gj = None
            err = np.full_like(G, np.nan)
        tau = integrated_autocorrelation_time(np.asarray(self.mags) ** 2)
        return dict(r=self.r, G=G, err=err, C=Craw, const=const, subtract=subtract,
                    n_samples=b["n_samples"], block_size=b["block_size"], n_blocks=nb,
                    tau_int_m2=tau, jackknife=Gj, m_mean=float(mb.mean()),
                    mabs_mean=float(mab.mean()))


def leave_one_out_means(samples):
    """Jackknife samples of a mean: row k is the mean over all rows except k.

    For per-chain (or per-block) estimates ``samples`` of shape (n, ...), the list can be
    passed as ``jackknife`` to the fit functions below.
    """
    samples = np.asarray(samples, dtype=float)
    n = len(samples)
    if n < 2:
        return None
    return (samples.sum(axis=0)[None] - samples) / (n - 1)


# ------------------------------------------------------------------------ fits
def _wls(x, y, w):
    """Weighted least squares y = A + B x; returns (A, B)."""
    W = w.sum()
    xm = (w * x).sum() / W
    ym = (w * y).sum() / W
    B = (w * (x - xm) * (y - ym)).sum() / (w * (x - xm) ** 2).sum()
    A = ym - B * xm
    return A, B


def exp_prefactor(T, ornstein_zernike=True):
    """Power p of the prefactor r^(-p) in the asymptotic form of the connected correlation:
    the 2D Ornstein-Zernike r^(-1/2) above Tc, r^(-2) below Tc (Wu 1966), none if disabled."""
    if not ornstein_zernike:
        return 0.0
    return 2.0 if (T is not None and T < TC * (1 - TC_RTOL)) else 0.5


def default_subtraction(T):
    """Connected-part convention: <|m|>^2 below Tc (pure phase), <m>^2 at and above Tc."""
    return "abs" if T < TC * (1 - TC_RTOL) else "mean"


def default_fit_kind(T, rtol=0.005):
    """Power law within ``rtol`` of Tc, exponential elsewhere."""
    return "power" if abs(T / TC - 1) < rtol else "exp"


def default_fit_range(kind, L, T=None, rmin=None, rmax=None):
    """Default fit window: power law on [2, L/4]; exponential on [xi, 6 xi] using the exact
    infinite-lattice xi(T) (above and below Tc; the ordered-phase xi is the pure-phase one)."""
    if kind == "power":
        return (rmin or 2), (rmax or L // 4)
    xi = None
    if T is not None and abs(T / TC - 1) > TC_RTOL:
        xi = float(correlation_length(T))
    if xi is None or not np.isfinite(xi):
        return (rmin or 2), (rmax or L // 4)
    return (rmin or max(2, int(round(xi)))), (rmax or max(int(round(6 * xi)), (rmin or 2) + 4, 8))


def fit_power_law(r, G, err=None, rmin=2, rmax=None, jackknife=None):
    """Fit G = A r^(-eta) on rmin <= r <= rmax (log-log, weighted by err).

    Returns dict(eta, eta_err, A, r_used) where eta_err is the jackknife error if
    per-block jackknife samples of G are given, else the WLS estimate."""
    r = np.asarray(r); G = np.asarray(G)
    if rmax is None:
        rmax = r.max()
    sel = (r >= rmin) & (r <= rmax) & (G > 0)
    if sel.sum() < 2:
        return None
    x = np.log(r[sel]); y = np.log(G[sel])
    if err is not None and np.all(np.isfinite(err[sel])) and np.all(err[sel] > 0):
        w = (G[sel] / err[sel]) ** 2
    else:
        w = np.ones_like(x)
    A, B = _wls(x, y, w)
    eta = -B
    eta_err = np.nan
    if jackknife is not None:
        vals = []
        for Gk in jackknife:
            ok = sel & (Gk > 0)
            if ok.sum() < 2:
                continue
            _, Bk = _wls(np.log(r[ok]), np.log(Gk[ok]), w[ok[sel]])
            vals.append(-Bk)
        if len(vals) >= 2:
            vals = np.asarray(vals)
            eta_err = np.sqrt((len(vals) - 1) / len(vals) * ((vals - vals.mean()) ** 2).sum())
    return dict(eta=float(eta), eta_err=float(eta_err), A=float(np.exp(A)),
                rmin=float(r[sel].min()), rmax=float(r[sel].max()), n_points=int(sel.sum()))


def fit_exponential(r, G, err=None, rmin=2, rmax=None, ornstein_zernike=False, jackknife=None,
                    prefactor=None):
    """Fit ln(G r^p) = A - r/xi on rmin <= r <= rmax, i.e. G = A r^(-p) e^(-r/xi).

    ``prefactor`` p defaults to 1/2 (2D Ornstein-Zernike) when ``ornstein_zernike`` is set
    and 0 otherwise; below Tc the exact asymptotics have p = 2 (use ``exp_prefactor``).
    Returns dict(xi, xi_err, A, prefactor, ...)."""
    r = np.asarray(r); G = np.asarray(G)
    if rmax is None:
        rmax = r.max()
    sel = (r >= rmin) & (r <= rmax) & (G > 0)
    if sel.sum() < 2:
        return None
    x = r[sel]
    p = (0.5 if ornstein_zernike else 0.0) if prefactor is None else float(prefactor)
    corr = p * np.log(x) if p else 0.0
    y = np.log(G[sel]) + corr
    if err is not None and np.all(np.isfinite(err[sel])) and np.all(err[sel] > 0):
        w = (G[sel] / err[sel]) ** 2
    else:
        w = np.ones_like(x)
    A, B = _wls(x, y, w)
    xi = -1.0 / B if B < 0 else np.inf
    xi_err = np.nan
    if jackknife is not None:
        vals = []
        for Gk in jackknife:
            ok = sel & (Gk > 0)
            if ok.sum() < 2:
                continue
            xk = r[ok]
            ck = p * np.log(xk) if p else 0.0
            _, Bk = _wls(xk, np.log(Gk[ok]) + ck, w[ok[sel]])
            if Bk < 0:
                vals.append(-1.0 / Bk)
        if len(vals) >= 2:
            vals = np.asarray(vals)
            xi_err = np.sqrt((len(vals) - 1) / len(vals) * ((vals - vals.mean()) ** 2).sum())
    return dict(xi=float(xi), xi_err=float(xi_err), A=float(np.exp(A)),
                rmin=float(x.min()), rmax=float(x.max()), n_points=int(sel.sum()),
                ornstein_zernike=bool(p > 0), prefactor=float(p))


# ----------------------------------------------------- energy field and three-point products
def energy_field(spins):
    """Site-centred energy e(x) = s(x) [s(x+e0) + s(x-e0) + s(x+e1) + s(x-e1)] / 4 on the periodic
    lattice.  Its lattice mean is -E / (2N), with E = -sum_<ij> s_i s_j the total energy; its
    connected correlations decay as <e e>_c -> A_e r^-2 at Tc with A_e = 1 / pi^2 = 0.10132."""
    s = np.asarray(spins, dtype=np.float64)
    return 0.25 * s * (np.roll(s, 1, 0) + np.roll(s, -1, 0) + np.roll(s, 1, 1) + np.roll(s, -1, 1))


def three_point(spins, a, bs, energy=None):
    """Translation-averaged three-point products of one periodic configuration.

    For the spin pair displaced by ``a`` = (a0, a1) (array-index displacement: rows, columns) and
    each third-point displacement b = (b0, b1) in ``bs``,

        Y(b) = (1/N) sum_x s(x) s(x + a) e(x + b),

    with e the site-centred energy (``energy_field``; pass ``energy`` to reuse a computed field).
    Returns (Y, P, E): the array Y over ``bs``, P = (1/N) sum_x s(x) s(x + a) and E = (1/N) sum_x e(x).
    The connected three-point function is the ensemble average <Y(b)> - <P> <E>, and the two-point
    function of the pair is <P>.
    """
    s = np.asarray(spins, dtype=np.float64)
    e = energy_field(s) if energy is None else np.asarray(energy, dtype=np.float64)
    pair = s * np.roll(s, (-int(a[0]), -int(a[1])), axis=(0, 1))
    Y = np.array([np.mean(pair * np.roll(e, (-int(b[0]), -int(b[1])), axis=(0, 1))) for b in bs])
    return Y, float(pair.mean()), float(e.mean())


def three_point_map(spins, a, half_width, energy=None):
    """Y(b) of ``three_point`` for every b = (b0, b1) with |b0|, |b1| <= half_width, computed with FFTs.

    Returns (Y, P, E) with Y[b0 + half_width, b1 + half_width] = (1/N) sum_x s(x) s(x + a) e(x + b).
    """
    s = np.asarray(spins, dtype=np.float64)
    e = energy_field(s) if energy is None else np.asarray(energy, dtype=np.float64)
    pair = s * np.roll(s, (-int(a[0]), -int(a[1])), axis=(0, 1))
    full = np.fft.irfft2(np.conj(np.fft.rfft2(pair)) * np.fft.rfft2(e), s=s.shape) / s.size
    W = int(half_width)
    i0 = np.arange(-W, W + 1) % s.shape[0]
    i1 = np.arange(-W, W + 1) % s.shape[1]
    return full[np.ix_(i0, i1)], float(pair.mean()), float(e.mean())
