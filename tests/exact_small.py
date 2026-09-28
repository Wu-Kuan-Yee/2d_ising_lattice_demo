"""Exact enumeration of a small L x L lattice (used to validate the kernels)."""
import numpy as np


def enumerate_moments(L, T, periodic):
    N = L * L
    states = ((np.arange(2 ** N)[:, None] >> np.arange(N)) & 1) * 2 - 1  # (2^N, N) of +-1
    s = states.reshape(-1, L, L).astype(np.int64)
    E = -(s * np.roll(s, -1, axis=1)).sum(axis=(1, 2)) - (s * np.roll(s, -1, axis=2)).sum(axis=(1, 2))
    if not periodic:
        E += (s[:, :, -1] * s[:, :, 0]).sum(axis=1) + (s[:, -1, :] * s[:, 0, :]).sum(axis=1)
    M = s.sum(axis=(1, 2))
    w = np.exp(-(E - E.min()) / T)
    Z = w.sum()
    return dict(E=(w * E).sum() / Z, absM=(w * np.abs(M)).sum() / Z, M2=(w * M * M).sum() / Z,
                E2=(w * E * E).sum() / Z, lnZ=np.log(Z) - E.min() / T)
