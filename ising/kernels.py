"""Numba kernels: energy, Metropolis (sequential checkerboard / random site) and Wolff.

Conventions (J = k_B = 1):
    H = -sum_<ij> s_i s_j,   s_i = +-1,   P[s] ~ exp(-H/T).
``periodic=True`` gives a torus, ``False`` free (open) boundaries.  All kernels use
numba's own global random stream: call ``seed_rng(seed)`` once for reproducible runs.
"""
import numpy as np
from numba import njit


@njit(cache=True)
def seed_rng(seed):
    """Seed numba's random generator (independent of numpy's)."""
    np.random.seed(seed)


@njit(cache=True)
def energy(spins, periodic):
    """Total energy -sum_<ij> s_i s_j counting each bond once."""
    L, M = spins.shape
    e = 0
    for i in range(L):
        for j in range(M):
            s = spins[i, j]
            if j + 1 < M:
                e -= s * spins[i, j + 1]
            elif periodic:
                e -= s * spins[i, 0]
            if i + 1 < L:
                e -= s * spins[i + 1, j]
            elif periodic:
                e -= s * spins[0, j]
    return e


@njit(cache=True, inline="always")
def _local_field(spins, i, j, L, M, periodic):
    """Sum of the neighbouring spins of site (i, j)."""
    h = 0
    if i > 0:
        h += spins[i - 1, j]
    elif periodic:
        h += spins[L - 1, j]
    if i + 1 < L:
        h += spins[i + 1, j]
    elif periodic:
        h += spins[0, j]
    if j > 0:
        h += spins[i, j - 1]
    elif periodic:
        h += spins[i, M - 1]
    if j + 1 < M:
        h += spins[i, j + 1]
    elif periodic:
        h += spins[i, 0]
    return h


@njit(cache=True)
def local_field(spins, i, j, periodic):
    L, M = spins.shape
    return _local_field(spins, i, j, L, M, periodic)


@njit(cache=True)
def metropolis_sweep(spins, T, periodic, nsweeps):
    """``nsweeps`` checkerboard Metropolis sweeps (each site visited once per sweep).

    Flip of s_i costs dE = 2 s_i h_i with h_i the neighbour sum; accepted with
    probability min(1, exp(-dE/T)).  Returns the number of accepted flips.
    """
    L, M = spins.shape
    ptab = np.empty(9)
    for d in range(9):
        ptab[d] = np.exp(-d / T)
    accepted = 0
    for _ in range(nsweeps):
        for color in range(2):
            for i in range(L):
                for j in range((i + color) & 1, M, 2):
                    s = spins[i, j]
                    dE = 2 * s * _local_field(spins, i, j, L, M, periodic)
                    if dE <= 0 or np.random.random() < ptab[dE]:
                        spins[i, j] = -s
                        accepted += 1
    return accepted


@njit(cache=True)
def metropolis_random(spins, T, periodic, nattempts):
    """``nattempts`` single-site Metropolis updates at uniformly random sites.

    This is the textbook random-site version used by the single-flip demo; a
    'sweep' is L*M attempts.  Returns the number of accepted flips.
    """
    L, M = spins.shape
    ptab = np.empty(9)
    for d in range(9):
        ptab[d] = np.exp(-d / T)
    accepted = 0
    for _ in range(nattempts):
        i = np.random.randint(L)
        j = np.random.randint(M)
        s = spins[i, j]
        dE = 2 * s * _local_field(spins, i, j, L, M, periodic)
        if dE <= 0 or np.random.random() < ptab[dE]:
            spins[i, j] = -s
            accepted += 1
    return accepted


@njit(cache=True)
def wolff_steps_budget(spins, T, periodic, stack, nsteps, max_sites):
    """Up to ``nsteps`` Wolff single-cluster flips, stopping early once the flipped
    sites reach ``max_sites`` (the cluster in progress is always completed; ``max_sites``
    <= 0 means no limit).  Returns (clusters flipped, total flipped sites).

    The wall time of a cluster flip is proportional to its size, which varies by
    orders of magnitude with T and with the state of the chain, so a *site* budget
    is the reliable way to bound the time of a batch.
    """
    L, M = spins.shape
    p_add = 1.0 - np.exp(-2.0 / T)
    total = 0
    steps = 0
    for _ in range(nsteps):
        i0 = np.random.randint(L)
        j0 = np.random.randint(M)
        s0 = spins[i0, j0]
        spins[i0, j0] = -s0
        stack[0] = i0 * M + j0
        top = 1
        n = 1
        while top > 0:
            top -= 1
            idx = stack[top]
            i = idx // M
            j = idx - i * M
            # up
            if i > 0 or periodic:
                ni = i - 1 if i > 0 else L - 1
                if spins[ni, j] == s0 and np.random.random() < p_add:
                    spins[ni, j] = -s0
                    stack[top] = ni * M + j
                    top += 1
                    n += 1
            # down
            if i + 1 < L or periodic:
                ni = i + 1 if i + 1 < L else 0
                if spins[ni, j] == s0 and np.random.random() < p_add:
                    spins[ni, j] = -s0
                    stack[top] = ni * M + j
                    top += 1
                    n += 1
            # left
            if j > 0 or periodic:
                nj = j - 1 if j > 0 else M - 1
                if spins[i, nj] == s0 and np.random.random() < p_add:
                    spins[i, nj] = -s0
                    stack[top] = i * M + nj
                    top += 1
                    n += 1
            # right
            if j + 1 < M or periodic:
                nj = j + 1 if j + 1 < M else 0
                if spins[i, nj] == s0 and np.random.random() < p_add:
                    spins[i, nj] = -s0
                    stack[top] = i * M + nj
                    top += 1
                    n += 1
        total += n
        steps += 1
        if max_sites > 0 and total >= max_sites:
            break
    return steps, total


@njit(cache=True)
def wolff_steps(spins, T, periodic, stack, nsteps):
    """``nsteps`` Wolff single-cluster flips.  Returns the total number of flipped sites.

    A random seed site starts the cluster; each aligned neighbour joins with
    probability p_add = 1 - exp(-2/T).  Sites are flipped as they join, so the
    'aligned' test also excludes members.  ``stack`` is an int64 work array with
    at least L*M entries.
    """
    _, total = wolff_steps_budget(spins, T, periodic, stack, nsteps, 0)
    return total
