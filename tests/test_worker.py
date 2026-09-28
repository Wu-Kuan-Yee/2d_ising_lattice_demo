"""The live-chain worker, driven in-process through plain queues."""
import queue

import numpy as np
import pytest

from ising.exact import TC
from server.worker import MAX_L, MAX_STEP, Worker, pack_spins, unpack_spins


def make_worker(**config):
    return Worker(queue.Queue(), queue.Queue(), dict(dict(L=16, T=TC, seed=1), **config))


def drain(q):
    out = []
    while True:
        try:
            out.append(q.get_nowait())
        except queue.Empty:
            return out


def run_chunks(w, n):
    for _ in range(n):
        w.chunk()
        w.measure()


def test_pack_roundtrip():
    s = np.random.default_rng(0).choice(np.array([-1, 1], dtype=np.int8), size=(13, 13))
    assert np.array_equal(unpack_spins(pack_spins(s), 13), s)


def test_configure_measures_the_new_state():
    w = make_worker()
    w.handle(dict(cmd="configure", L=8, T=3.0, seed=2, init="up", algorithm="metropolis", periodic=True))
    assert w.s.L == 8 and w.s.algorithm == "metropolis" and w.phase == "equilibrating"
    assert (w.e, w.m) == (-2.0, 1.0)            # measured at once, not left over from the old lattice
    status = [m for m in drain(w.out_q) if m["type"] == "status"][-1]
    assert status["L"] == 8 and status["e"] == -2.0 and status["m"] == 1.0


def test_invalid_commands_are_rejected():
    w = make_worker()
    for cmd in (dict(cmd="set_T", T=None), dict(cmd="set_T", T=-1.0), dict(cmd="set_T", T=float("nan")),
                dict(cmd="configure", L=MAX_L + 1), dict(cmd="configure", L=1)):
        with pytest.raises(ValueError):
            w.handle(cmd)
    assert w.s.L == 16 and w.s.T == TC


def test_step_is_bounded():
    w = make_worker(algorithm="wolff")
    w.handle(dict(cmd="step", n=10**9))
    assert w.s.cluster_flips == MAX_STEP
    w.handle(dict(cmd="step", n=1))           # a single Wolff step reports the flipped cluster
    assert w.s.cluster_flips == MAX_STEP + 1 and w.last_mask is not None


@pytest.mark.parametrize("algorithm", ["wolff", "metropolis"])
def test_sampling_uses_a_fixed_interval(algorithm):
    """In the sampling phase every chunk advances the chain by exactly ``sample_units`` MC units
    and records one sample: an interval that depends on the trajectory would bias the statistics."""
    w = make_worker(L=32, algorithm=algorithm)
    w.handle(dict(cmd="start"))
    run_chunks(w, 3)                           # equilibration: time-budgeted chunks
    assert w.stats.n == 0
    w.handle(dict(cmd="phase", phase="sampling"))
    k = w.sample_units
    t0 = w.s.mc_time[0]
    for i in range(1, 8):
        run_chunks(w, 1)
        assert w.s.mc_time[0] - t0 == i * k
    assert w.stats.n == 7
    summary = w.stats.summary()
    assert summary["n"] == 7 and sum(summary["hist"]) == 7
    w.handle(dict(cmd="set_T", T=1.2 * TC))       # any parameter change restarts equilibration
    assert w.phase == "equilibrating" and w.stats.n == 0 and w.series["t"] == []


def test_switching_the_algorithm_keeps_the_configuration_and_restarts_statistics():
    w = make_worker(L=16, algorithm="wolff")
    w.handle(dict(cmd="phase", phase="sampling"))
    run_chunks(w, 5)
    spins = w.s.spins.copy()
    w.handle(dict(cmd="set_algorithm", algorithm="metropolis"))
    assert np.array_equal(w.s.spins, spins) and w.phase == "sampling" and w.stats.n == 0
    assert w.series["t"] == [] and w.s.mc_time[1] == "sweeps"
    run_chunks(w, 3)
    assert w.stats.n == 3


def test_correlation_message_uses_the_phase_conventions():
    w = make_worker(L=16, T=0.9 * TC)
    w.handle(dict(cmd="options", accumulate_corr=True))
    w.handle(dict(cmd="phase", phase="sampling"))
    w.corr_every = 1
    run_chunks(w, 30)
    msg = w.corr_message()
    assert msg["subtract"] == "abs" and msg["fit_kind"] == "exp" and msg["n_samples"] == 30
    assert len(msg["r"]) == len(msg["G"]) == 9


def test_get_config_and_load():
    w = make_worker(L=12)
    w.handle(dict(cmd="get_config", req="abc"))
    msg = [m for m in drain(w.out_q) if m["type"] == "config"][0]
    assert msg["req"] == "abc" and msg["L"] == 12 and msg["meta"]["L"] == 12
    spins = unpack_spins(msg["spins"], 12)
    spins[:6] *= -1
    w.handle(dict(cmd="load", spins=pack_spins(spins), L=12, meta={"T": 3.0}, name="x"))
    assert np.array_equal(w.s.spins, spins) and w.s.T == 3.0 and w.source == "loaded: x"
    assert len(w.series["t"]) == 1 and w.m == float(spins.mean())
