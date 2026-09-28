"""Stateful Monte Carlo sampler wrapping the numba kernels."""
import numpy as np

from . import kernels
from .exact import TC

ALGORITHMS = ("metropolis", "wolff")
INITS = ("random", "up", "down")


class IsingSampler:
    """One Ising configuration plus the Markov-chain bookkeeping around it.

    Parameters
    ----------
    L : number of rows (an L x L square lattice unless ``M`` is given)
    M : number of columns; an L x M lattice (default: M = L)
    T : temperature in units of J/k_B
    periodic : torus (True) or free boundaries (False)
    seed : seed for both the initial configuration and the update stream
    init : 'random' | 'up' | 'down'
    algorithm : 'metropolis' (checkerboard sweeps) | 'wolff' (single-cluster flips)

    Monte Carlo 'time' is counted in sweeps for Metropolis and in cluster flips for
    Wolff; ``equivalent_sweeps`` converts Wolff work to flipped-sites / N.  Neither
    is physical time: they only label the sampling process.
    """

    def __init__(self, L=64, T=TC, periodic=True, seed=0, init="random", algorithm="wolff", M=None):
        self.L = int(L)
        self.M = int(M) if M is not None else self.L
        if self.L < 2 or self.M < 2:
            raise ValueError("L and M must be >= 2")
        self.N = self.L * self.M
        self.set_temperature(T)
        self.periodic = bool(periodic)
        self.set_algorithm(algorithm)
        self.seed = int(seed)
        self.init = init
        self._stack = np.empty(self.N, dtype=np.int64)
        self.reset(seed=seed, init=init)

    # ------------------------------------------------------------------ state
    def reset(self, seed=None, init=None):
        """Fresh configuration; restarts the random streams and the MC clocks."""
        if seed is not None:
            self.seed = int(seed)
        if init is not None:
            if init not in INITS:
                raise ValueError(f"init must be one of {INITS}")
            self.init = init
        rng = np.random.default_rng(self.seed)
        if self.init == "random":
            self.spins = rng.choice(np.array([-1, 1], dtype=np.int8), size=(self.L, self.M))
        elif self.init == "up":
            self.spins = np.ones((self.L, self.M), dtype=np.int8)
        else:
            self.spins = -np.ones((self.L, self.M), dtype=np.int8)
        kernels.seed_rng(self.seed)
        self.sweeps = 0.0          # Metropolis sweeps performed
        self.cluster_flips = 0     # Wolff clusters flipped
        self.flipped_sites = 0     # sites flipped by Wolff (for equivalent sweeps)
        self.accepted = 0          # accepted Metropolis flips

    def set_spins(self, spins):
        spins = np.ascontiguousarray(spins, dtype=np.int8)
        if spins.shape != (self.L, self.M):
            self.L, self.M = spins.shape
            self.N = self.L * self.M
            self._stack = np.empty(self.N, dtype=np.int64)
        self.spins = spins.copy()

    def set_temperature(self, T):
        T = float(T)
        if not (np.isfinite(T) and T > 0):
            raise ValueError(f"temperature must be a positive number, got {T!r}")
        self.T = T

    def set_algorithm(self, algorithm):
        if algorithm not in ALGORITHMS:
            raise ValueError(f"algorithm must be one of {ALGORITHMS}")
        self.algorithm = algorithm

    # ---------------------------------------------------------------- updates
    def update(self, n=1):
        """Perform ``n`` MC units (sweeps or cluster flips) with the current algorithm."""
        if self.algorithm == "metropolis":
            self.accepted += kernels.metropolis_sweep(self.spins, self.T, self.periodic, int(n))
            self.sweeps += n
        else:
            flipped = kernels.wolff_steps(self.spins, self.T, self.periodic, self._stack, int(n))
            self.cluster_flips += n
            self.flipped_sites += flipped
        return self

    def update_budget(self, n, max_sites):
        """Wolff: up to ``n`` cluster flips, stopping once ``max_sites`` sites have been
        flipped (wall time is proportional to flipped sites, not to cluster flips).
        Metropolis: exactly ``n`` sweeps.  Returns the number of MC units performed."""
        if self.algorithm == "metropolis":
            self.update(n)
            return int(n)
        steps, flipped = kernels.wolff_steps_budget(self.spins, self.T, self.periodic, self._stack,
                                                    int(n), int(max_sites))
        self.cluster_flips += int(steps)
        self.flipped_sites += int(flipped)
        return int(steps)

    def wolff_step_with_mask(self):
        """One cluster flip; returns the boolean mask of the flipped cluster."""
        before = self.spins.copy()
        flipped = kernels.wolff_steps(self.spins, self.T, self.periodic, self._stack, 1)
        self.cluster_flips += 1
        self.flipped_sites += flipped
        return before != self.spins

    def run_sweeps(self, n_sweeps, min_units=1):
        """Advance by ``n_sweeps`` *equivalent* sweeps -- FOR EQUILIBRATION ONLY.

        Metropolis: exactly n_sweeps sweeps.  Wolff: cluster flips until the number
        of flipped sites has grown by n_sweeps * N (and at least ``min_units`` flips).
        This makes 'how much MC work' comparable across temperatures, where Wolff
        clusters range from a few sites (T >> Tc) to a finite fraction of N (T <= Tc).

        The stopping time depends on the trajectory (it is reached right after the
        cluster that crossed the threshold), so configurations taken at these times
        are a *biased* sample of the Boltzmann distribution.  Never use it between
        measurements: use ``update(k)`` with a fixed k from ``units_per_sweep``.
        Returns the number of MC units performed.
        """
        if self.algorithm == "metropolis":
            n = max(int(round(n_sweeps)), min_units)
            self.update(n)
            return n
        target = self.flipped_sites + n_sweeps * self.N
        units = 0
        while self.flipped_sites < target or units < min_units:
            # batch size from the running mean cluster size of the whole chain (individual
            # clusters at Tc range from 1 site to most of the lattice, so a per-batch
            # estimate would overshoot wildly); small batches keep the overshoot small.
            mean_cluster = max(1.0, self.flipped_sites / max(1, self.cluster_flips))
            remaining = max(target - self.flipped_sites, 0)
            k = int(remaining / mean_cluster) if remaining > 0 else 0
            if units < min_units:
                k = max(k, min(min_units - units, 256))
            k = min(max(k, 1), 256)
            self.update(k)
            units += k
        return units

    def equilibrate(self, n_sweeps=200, min_units=None):
        """Equilibrate from the current state: ``n_sweeps`` equivalent sweeps and at
        least ``min_units`` MC units (default 4 L cluster flips for Wolff), followed by
        a fixed extra stretch of ``units_per_sweep`` units so that the state handed to
        the sampling stage is not one selected by the adaptive stopping rule."""
        if min_units is None:
            min_units = 4 * max(self.L, self.M) if self.algorithm == "wolff" else 1
        n = self.run_sweeps(n_sweeps, min_units)
        k = self.units_per_sweep()
        self.update(k)
        return n + k

    def units_per_sweep(self):
        """Fixed number of MC units that amount to about one equivalent sweep: 1 for
        Metropolis; N / <cluster size> for Wolff, using the running mean cluster size
        of this chain.  Use it to choose a *fixed* sampling interval."""
        if self.algorithm == "metropolis" or self.cluster_flips == 0:
            return 1
        mean_cluster = max(1.0, self.flipped_sites / self.cluster_flips)
        return max(1, int(round(self.N / mean_cluster)))

    # ----------------------------------------------------------- observables
    @property
    def equivalent_sweeps(self):
        return self.sweeps + self.flipped_sites / self.N

    @property
    def mc_time(self):
        """(value, unit) of the Markov-chain clock for the current algorithm."""
        if self.algorithm == "metropolis":
            return self.sweeps, "sweeps"
        return self.cluster_flips, "cluster flips"

    def energy(self):
        return int(kernels.energy(self.spins, self.periodic))

    def energy_per_site(self):
        return self.energy() / self.N

    def magnetization(self):
        """m = (1/N) sum s_i, in [-1, 1]."""
        return float(self.spins.sum(dtype=np.int64)) / self.N

    def metadata(self):
        return {
            "model": "2D Ising, square lattice, nearest-neighbour ferromagnet, J=k_B=1, h=0",
            "L": self.L,
            "M": self.M,
            "T": self.T,
            "T_over_Tc": self.T / TC,
            "boundary": "periodic" if self.periodic else "free",
            "seed": self.seed,
            "init": self.init,
            "algorithm": self.algorithm,
            "sweeps": self.sweeps,
            "cluster_flips": self.cluster_flips,
            "equivalent_sweeps": self.equivalent_sweeps,
        }
