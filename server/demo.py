"""Tiny lattice for the single-spin-flip teaching scene (lives in the server process)."""
import numpy as np

from ising import kernels
from ising.exact import TC


class DemoLattice:
    """A small lattice updated one Metropolis attempt at a time, reporting every detail
    (site, neighbours, local field, energy change, acceptance probability, random number)."""

    def __init__(self, L=12, T=TC, seed=0, init="random", periodic=True):
        self.reset(L, T, seed, init, periodic)

    def reset(self, L=None, T=None, seed=None, init=None, periodic=None):
        self.L = int(L or getattr(self, "L", 12))
        self.T = float(T if T is not None else getattr(self, "T", TC))
        self.seed = int(seed if seed is not None else getattr(self, "seed", 0))
        self.init = init or getattr(self, "init", "random")
        self.periodic = bool(periodic if periodic is not None else getattr(self, "periodic", True))
        self.rng = np.random.default_rng(self.seed)
        if self.init == "random":
            self.spins = self.rng.choice(np.array([-1, 1], dtype=np.int8), size=(self.L, self.L))
        else:
            self.spins = np.full((self.L, self.L), 1 if self.init == "up" else -1, dtype=np.int8)
        self.attempts = 0
        self.accepted = 0
        self.last = None

    def set_T(self, T):
        self.T = float(T)

    def neighbours(self, i, j):
        L = self.L
        out = []
        for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ni, nj = i + di, j + dj
            if self.periodic:
                out.append((ni % L, nj % L))
            elif 0 <= ni < L and 0 <= nj < L:
                out.append((ni, nj))
        return out

    def step(self, site=None):
        """One Metropolis attempt at ``site`` (or a random site); returns all the details."""
        if site is None:
            i, j = (int(x) for x in self.rng.integers(0, self.L, size=2))
        else:
            i, j = int(site[0]) % self.L, int(site[1]) % self.L
        s = int(self.spins[i, j])
        nb = self.neighbours(i, j)
        h = int(sum(int(self.spins[a, b]) for a, b in nb))
        dE = 2 * s * h
        p = 1.0 if dE <= 0 else float(np.exp(-dE / self.T))
        u = float(self.rng.random())
        accepted = dE <= 0 or u < p
        if accepted:
            self.spins[i, j] = -s
            self.accepted += 1
        self.attempts += 1
        self.last = dict(i=i, j=j, s=s, neighbours=nb, h=h, dE=dE, p=p, u=u, accepted=bool(accepted),
                         T=self.T, attempts=self.attempts, accepted_total=self.accepted)
        return self.last

    def run(self, n):
        """``n`` random-site attempts using the compiled kernel (no per-step details)."""
        kernels.seed_rng(int(self.rng.integers(0, 2**31 - 1)))
        acc = kernels.metropolis_random(self.spins, self.T, self.periodic, int(n))
        self.attempts += int(n)
        self.accepted += int(acc)
        self.last = None
        return acc

    def state(self):
        e = int(kernels.energy(self.spins, self.periodic))
        return dict(L=self.L, T=self.T, T_over_Tc=self.T / TC, seed=self.seed, periodic=self.periodic,
                    spins=self.spins.tolist(), energy=e, energy_per_site=e / self.L**2,
                    magnetization=float(self.spins.mean()), attempts=self.attempts, accepted=self.accepted,
                    last=self.last)
