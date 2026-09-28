"""Simulation worker: one Ising Markov chain living in its own process.

The web server sends commands through ``cmd_q`` and receives status / frame /
config messages through ``out_q``.  Statistics are only accumulated in the
'sampling' phase; any change of T, L, seed, initial state or a reset puts the
chain back into the 'equilibrating' phase and clears the statistics.
"""
import contextlib
import multiprocessing as mp
import queue
import time
import traceback

import numpy as np

from ising.correlation import (
    CorrelationAccumulator,
    default_fit_kind,
    default_fit_range,
    default_subtraction,
    exp_prefactor,
    fit_exponential,
    fit_power_law,
    integrated_autocorrelation_time,
)
from ising.exact import TC
from ising.sampler import IsingSampler

CHUNK_SECONDS = 0.035      # MC work per loop iteration
FRAME_INTERVAL = 0.05      # seconds between frames pushed to the UI
STATUS_INTERVAL = 0.10
CORR_INTERVAL = 0.25       # at most one G(r) accumulation per this many seconds
HIST_BINS = 81
MAX_L = 4096               # largest lattice the live chain accepts
MAX_STEP = 1000            # largest number of MC units for one "step" command


def pack_spins(spins):
    """Spins as a bit string (1 = up), row-major, most significant bit first."""
    return np.packbits(spins > 0, axis=None).tobytes()


def unpack_spins(buf, L):
    """Inverse of ``pack_spins`` for an L x L lattice."""
    bits = np.unpackbits(np.frombuffer(buf, dtype=np.uint8), count=L * L)
    return (bits.astype(np.int8) * 2 - 1).reshape(L, L)


class Stats:
    """Accumulators for the sampling phase."""

    def __init__(self, L, periodic):
        self.L, self.periodic = L, periodic
        self.reset()

    def reset(self):
        self.n = 0
        self.e = []
        self.m = []
        self.hist = np.zeros(HIST_BINS, dtype=np.int64)
        self.corr = CorrelationAccumulator(self.L, self.periodic)
        self.last_corr_time = 0.0

    def add(self, e, m):
        self.n += 1
        self.e.append(e)
        self.m.append(m)
        b = int((m + 1) / 2 * (HIST_BINS - 1) + 0.5)
        self.hist[min(max(b, 0), HIST_BINS - 1)] += 1

    def summary(self):
        if self.n == 0:
            return dict(n=0)
        e = np.asarray(self.e); m = np.asarray(self.m)
        tau_e = integrated_autocorrelation_time(e)
        tau_m = integrated_autocorrelation_time(np.abs(m))
        def err(x, tau):
            return float(x.std() * np.sqrt(2 * tau / len(x))) if len(x) > 1 else float("nan")
        return dict(n=self.n, e_mean=float(e.mean()), e_err=err(e, tau_e), m_mean=float(m.mean()),
                    mabs_mean=float(np.abs(m).mean()), mabs_err=err(np.abs(m), tau_m),
                    m2_mean=float((m * m).mean()), tau_int_e=float(tau_e), tau_int_mabs=float(tau_m),
                    hist=self.hist.tolist(), hist_edges=[-1.0, 1.0],
                    corr_samples=self.corr.n)


class Worker:
    """The live Markov chain.  ``handle`` executes one command, ``chunk`` runs a slice of MC
    work, ``measure`` records the current observables; ``run`` is the event loop."""

    def __init__(self, cmd_q, out_q, config):
        self.cmd_q, self.out_q = cmd_q, out_q
        self.running = False
        self.phase = "equilibrating"
        self.options = dict(accumulate_corr=False, highlight_cluster=False, corr_subtract="auto",
                            fit_kind="auto", fit_rmin=2, fit_rmax=None, fit_oz=True, speed=1.0)
        self.source = "fresh"
        self.last_cluster_frac = None
        self.last_mask = None
        self.series = dict(t=[], e=[], m=[])
        self.units_per_chunk = 1
        self.last_rate = 0.0
        self.site_rate = 2e7          # Wolff sites flipped per second (measured, conservative start)
        self.sample_units = 1
        self.corr_every = 1
        self.configure(**config)

    # ------------------------------------------------------------- commands
    def configure(self, L=256, T=TC, periodic=True, seed=0, init=None, algorithm="wolff"):
        if init is None:
            init = "up" if algorithm == "wolff" else "random"
        self.s = IsingSampler(L=L, T=T, periodic=periodic, seed=seed, init=init, algorithm=algorithm)
        self.stats = Stats(L, periodic)
        self.phase = "equilibrating"
        self.source = "fresh"
        self.series = dict(t=[], e=[], m=[])
        self.units_per_chunk = 1
        self.last_mask = None
        self.last_cluster_frac = None
        self.measure()

    def handle(self, cmd):
        kind = cmd.get("cmd")
        if kind == "configure":
            L = int(cmd.get("L", self.s.L))
            if not 2 <= L <= MAX_L:
                raise ValueError(f"configure: L must be between 2 and {MAX_L}, got {L}")
            self.configure(L=L, T=float(cmd.get("T", self.s.T)),
                           periodic=bool(cmd.get("periodic", self.s.periodic)), seed=int(cmd.get("seed", self.s.seed)),
                           init=cmd.get("init"), algorithm=cmd.get("algorithm", self.s.algorithm))
        elif kind == "set_T":
            T = cmd.get("T")
            if not isinstance(T, (int, float)) or not np.isfinite(T) or T <= 0:
                raise ValueError(f"set_T: temperature must be a positive number, got {T!r}")
            self.s.set_temperature(float(T))
            self.units_per_chunk = 1                 # cost per unit changes with T: re-measure
            self.begin_equilibration()
        elif kind == "set_algorithm":
            # the configuration is kept (same equilibrium distribution), but the MC clock changes units
            # and the autocorrelations change: the time series and the statistics start afresh
            self.s.set_algorithm(cmd["algorithm"])
            self.units_per_chunk = 1
            self.series = dict(t=[], e=[], m=[])
            if self.phase == "sampling":
                self.start_sampling()        # the first sample follows the first chunk, as always
        elif kind == "start":
            self.running = True
        elif kind == "pause":
            self.running = False
        elif kind == "reset":
            self.s.reset(seed=cmd.get("seed"), init=cmd.get("init"))
            self.units_per_chunk = 1
            self.begin_equilibration()
            self.source = "fresh"
            self.measure()
        elif kind == "phase":
            if cmd["phase"] == "sampling":
                self.start_sampling()
            else:
                self.phase = "equilibrating"
        elif kind == "clear_stats":
            self.stats.reset()
        elif kind == "options":
            self.options.update({k: v for k, v in cmd.items() if k != "cmd"})
        elif kind == "step":
            n = min(max(int(cmd.get("n", 1)), 1), MAX_STEP)
            if self.s.algorithm == "wolff" and n == 1:
                self.last_mask = self.s.wolff_step_with_mask()
                self.last_cluster_frac = float(self.last_mask.sum()) / self.s.N
            else:
                self.s.update(n)
                self.last_mask = None
            self.measure(force=True)
            self.send_frame(force=True)
        elif kind == "load":
            spins = unpack_spins(cmd["spins"], int(cmd["L"]))
            meta = cmd.get("meta", {})
            self.configure(L=spins.shape[0], T=float(meta.get("T", self.s.T)),
                           periodic=meta.get("boundary", "periodic") == "periodic",
                           seed=int(cmd.get("seed", self.s.seed + 1)), init="up",
                           algorithm=cmd.get("algorithm", self.s.algorithm))
            self.s.set_spins(spins)
            self.units_per_chunk = 1
            self.source = f"loaded: {cmd.get('name', 'file')}"
            self.phase = "equilibrating"
            self.series = dict(t=[], e=[], m=[])      # drop the point of the placeholder state
            self.measure(force=True)
            self.send_frame(force=True)
        elif kind == "get_config":
            self.out_q.put(dict(type="config", req=cmd.get("req"), L=self.s.L, spins=pack_spins(self.s.spins),
                                meta=self.metadata()))
        elif kind == "quit":
            raise SystemExit
        self.send_status(force=True)
        if kind in ("configure", "reset", "set_T"):
            self.send_frame(force=True)

    def begin_equilibration(self):
        """Back to the equilibration phase; statistics and the time series start afresh."""
        self.phase = "equilibrating"
        self.stats.reset()
        self.series = dict(t=[], e=[], m=[])
        self.last_mask = None

    def start_sampling(self):
        """Enter the sampling phase.  The measurement interval (in MC units) and the
        G(r) sub-sampling factor are fixed *now* and never adapted afterwards: an
        interval that depends on the trajectory (e.g. on how long the last clusters
        took) would bias the sample of the Boltzmann distribution."""
        s = self.s
        per_sweep = s.units_per_sweep()
        # about one equivalent sweep per measurement, but at least ~10 ms of work per chunk
        unit_time = 1.0 / max(self.last_rate, 1e-9) if self.last_rate > 0 else 1e-3
        mult = max(1, int(np.ceil(0.01 / max(per_sweep * unit_time, 1e-9))))
        self.sample_units = per_sweep * mult
        chunk_time = self.sample_units * unit_time
        self.corr_every = max(1, int(np.ceil(CORR_INTERVAL / max(chunk_time, 1e-9))))
        self.stats.reset()
        self.phase = "sampling"

    # ---------------------------------------------------------------- work
    def chunk(self):
        """Run about CHUNK_SECONDS of MC work.

        Sampling phase: exactly ``sample_units`` units (the interval fixed by start_sampling).
        Equilibration: units are run in batches until the time budget is used up, so the
        cost per unit is re-measured continuously.  (An earlier version ran a count adapted
        from the *previous* chunk; after a jump from a hot temperature, where a cluster
        flip is microseconds, to T_c, where it is a millisecond, one chunk took tens of
        seconds and the worker ignored every command meanwhile.)
        """
        s = self.s
        speed = float(self.options.get("speed", 1.0))
        highlight = bool(self.options.get("highlight_cluster")) and s.algorithm == "wolff"
        t0 = time.perf_counter()
        f0, c0 = s.flipped_sites, s.cluster_flips
        if self.phase == "sampling":
            n = self.sample_units                      # fixed interval (see start_sampling)
            self.last_mask = self._run_units(n, highlight)
            done = n
        else:
            budget = CHUNK_SECONDS * max(speed, 0.02)
            done = 0
            batch = max(1, self.units_per_chunk // 4)
            while True:
                now = time.perf_counter()
                remaining = budget - (now - t0)
                if remaining <= 0:
                    break
                tb = now
                if s.algorithm == "wolff" and not highlight:
                    # the cost of a cluster flip varies by orders of magnitude (with T and along the
                    # chain right after a temperature change); the cost per flipped *site* does not,
                    # so the batch is bounded by a site budget derived from the measured site rate
                    f_before = s.flipped_sites
                    k = s.update_budget(1_000_000, max(1, int(remaining * self.site_rate)))
                    done += k
                    dtb = time.perf_counter() - tb
                    if dtb > 0.002:
                        self.site_rate = 0.5 * self.site_rate + 0.5 * (s.flipped_sites - f_before) / dtb
                    self.last_mask = None
                else:
                    self.last_mask = self._run_units(batch, highlight)
                    done += batch
                    per_unit = max((time.perf_counter() - tb) / batch, 1e-9)
                    rem = budget - (time.perf_counter() - t0)
                    if rem <= 0.5 * per_unit:
                        break
                    batch = max(1, min(int(rem / per_unit), 4 * batch))
        dt = max(time.perf_counter() - t0, 1e-6)
        if s.algorithm == "wolff":
            if highlight and self.last_mask is not None:
                self.last_cluster_frac = float(self.last_mask.sum()) / s.N
            else:
                self.last_cluster_frac = (s.flipped_sites - f0) / max(1, s.cluster_flips - c0) / s.N
        self.last_rate = done / dt
        self.units_per_chunk = max(1, int(CHUNK_SECONDS * self.last_rate))
        if speed < 1:
            time.sleep(min(max(CHUNK_SECONDS - dt, 0.0) if self.phase != "sampling" else dt * (1.0 / speed - 1.0), 0.5))

    def _run_units(self, n, highlight):
        """n MC units; returns the last cluster mask when highlighting, else None."""
        s = self.s
        if highlight:
            mask = None
            for _ in range(n):
                mask = s.wolff_step_with_mask()
            return mask
        s.update(n)
        return None

    def measure(self, force=False):
        """Record e and m of the current configuration (time series; statistics when sampling)."""
        s = self.s
        e = s.energy_per_site()
        m = s.magnetization()
        self.e, self.m = e, m
        t = s.mc_time[0]
        self.series["t"].append(t); self.series["e"].append(e); self.series["m"].append(m)
        if len(self.series["t"]) > 4000:
            for k in self.series:
                self.series[k] = self.series[k][::2]
        if self.phase == "sampling":
            self.stats.add(e, m)
            if self.options.get("accumulate_corr") and (self.stats.n % self.corr_every == 0):
                self.stats.corr.add(s.spins, e)

    # ------------------------------------------------------------ messages
    def metadata(self):
        md = self.s.metadata()
        md.update(dict(phase=self.phase, source=self.source, energy_per_site=self.e, magnetization=self.m,
                       samples_in_stats=self.stats.n))
        return md

    def corr_message(self):
        acc = self.stats.corr
        if acc.n < 2:
            return None
        sub = self.options.get("corr_subtract", "auto")
        if sub == "auto":       # pure-phase convention below Tc, plain connected part otherwise
            sub = default_subtraction(self.s.T)
        res = acc.result(sub)
        if res is None:
            return None
        L = self.s.L
        kind = self.options.get("fit_kind", "auto")
        if kind == "auto":
            kind = default_fit_kind(self.s.T)
        rmin, rmax = default_fit_range(kind, L, self.s.T, self.options.get("fit_rmin") or None,
                                       self.options.get("fit_rmax") or None)
        rmax = min(rmax, L // 2)
        fit = None
        try:
            if kind == "power":
                fit = fit_power_law(res["r"], res["G"], res["err"], rmin, rmax, jackknife=res["jackknife"])
            else:
                fit = fit_exponential(res["r"], res["G"], res["err"], rmin, rmax, jackknife=res["jackknife"],
                                      prefactor=exp_prefactor(self.s.T, bool(self.options.get("fit_oz", True))))
        except Exception:
            fit = None
        return dict(r=res["r"].tolist(), G=res["G"].tolist(), err=np.nan_to_num(res["err"], nan=0.0).tolist(),
                    C=res["C"].tolist(), const=float(res["const"]), subtract=sub, n_samples=int(res["n_samples"]),
                    block_size=int(res["block_size"]), n_blocks=int(res["n_blocks"]),
                    tau_int_m2=float(res["tau_int_m2"]),
                    m_mean=res["m_mean"], mabs_mean=res["mabs_mean"], fit=fit, fit_kind=kind)

    def send_status(self, force=False):
        now = time.perf_counter()
        if not force and now - getattr(self, "_last_status", 0) < STATUS_INTERVAL:
            return
        self._last_status = now
        s = self.s
        t, unit = s.mc_time
        msg = dict(type="status", running=self.running, phase=self.phase, source=self.source,
                   L=s.L, T=s.T, T_over_Tc=s.T / TC, periodic=s.periodic, seed=s.seed, init=s.init,
                   algorithm=s.algorithm, mc_time=t, mc_unit=unit, equivalent_sweeps=s.equivalent_sweeps,
                   e=getattr(self, "e", None), m=getattr(self, "m", None),
                   rate_units_per_s=self.last_rate, last_cluster_frac=self.last_cluster_frac,
                   sample_units=self.sample_units if self.phase == "sampling" else None,
                   corr_every=self.corr_every if self.phase == "sampling" else None,
                   acceptance=(s.accepted / max(1.0, s.sweeps * s.N)) if s.algorithm == "metropolis" else None,
                   stats=self.stats.summary(), options=self.options,
                   series={k: v[-600:] for k, v in self.series.items()})
        if self.options.get("accumulate_corr") and self.phase == "sampling":
            if now - getattr(self, "_last_corr_msg", 0) > 0.5 or force:
                self._last_corr_msg = now
                msg["corr"] = self.corr_message()
        self.out_q.put(msg)

    def send_frame(self, force=False):
        now = time.perf_counter()
        if not force and now - getattr(self, "_last_frame", 0) < FRAME_INTERVAL:
            return
        self._last_frame = now
        msg = dict(type="frame", L=self.s.L, T=self.s.T, phase=self.phase, mc_time=self.s.mc_time[0],
                   spins=pack_spins(self.s.spins))
        if self.last_mask is not None and self.options.get("highlight_cluster"):
            msg["mask"] = np.packbits(self.last_mask, axis=None).tobytes()
        with contextlib.suppress(queue.Full):
            self.out_q.put(msg, timeout=0.5)

    # ---------------------------------------------------------------- loop
    def run(self):
        self.send_status(force=True)
        self.send_frame(force=True)
        while True:
            try:
                while True:
                    cmd = self.cmd_q.get(block=not self.running, timeout=0.2)
                    self.handle(cmd)
            except queue.Empty:
                pass
            except SystemExit:
                return
            except Exception:
                self.out_q.put(dict(type="error", text=traceback.format_exc()))
            if self.running:
                try:
                    self.chunk()
                    self.measure()
                    self.send_status()
                    self.send_frame()
                except Exception:
                    self.out_q.put(dict(type="error", text=traceback.format_exc()))
                    self.running = False


def worker_main(cmd_q, out_q, config):
    Worker(cmd_q, out_q, config).run()


def spawn(config=None):
    """Start the worker in a fresh process; returns (process, command queue, output queue)."""
    ctx = mp.get_context("spawn")
    cmd_q = ctx.Queue()
    out_q = ctx.Queue(maxsize=64)
    p = ctx.Process(target=worker_main, args=(cmd_q, out_q, config or {}), daemon=True)
    p.start()
    return p, cmd_q, out_q
