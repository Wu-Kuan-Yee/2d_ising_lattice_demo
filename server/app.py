"""FastAPI server: WebSocket bridge to the simulation worker + REST utilities.

Start from the project directory with

    python -m server.app [--port 8000] [--L 256] [--host 127.0.0.1]

(or ``ising-lab`` after ``pip install -e .``) and open http://127.0.0.1:8000.
"""
import argparse
import asyncio
import base64
import contextlib
import io
import json
import pathlib
import queue
import re
import signal
import sys
import time
import uuid
from contextlib import asynccontextmanager

import numpy as np
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from ising import __version__
from ising.coarse import block_spin_levels
from ising.conformal import make_map, render_original
from ising.correlation import (
    default_fit_kind,
    default_fit_range,
    default_subtraction,
    exp_prefactor,
    fit_exponential,
    fit_power_law,
    leave_one_out_means,
)
from ising.exact import TC, correlation_length, energy_per_site, magnetization
from ising.figures import comparison_figure, pair_figure, save_pair_pngs, temperature_label
from ising.io import list_configs, load_config, save_config
from ising.util import json_safe
from server.demo import DemoLattice
from server.worker import pack_spins, spawn, unpack_spins

ROOT = pathlib.Path(__file__).resolve().parents[1]

DATA = ROOT / "data"
CONFIG_DIR = DATA / "configs"
CORR_DIR = DATA / "correlation"
FIG_DIR = ROOT / "figures"
WEB_DIR = ROOT / "web"

INITIAL = dict(L=256, T=TC, periodic=True, seed=0, init="up", algorithm="wolff")


class Hub:
    """Owns the worker process and fans its messages out to WebSocket clients."""

    def __init__(self):
        self.clients = set()
        self.latest_status = None
        self.latest_frame = None      # dict(L, T, phase, mc_time, spins bytes, mask bytes|None)
        self.pending = {}             # req id -> Future for get_config
        self.demo = DemoLattice()

    def start(self, config):
        self.proc, self.cmd_q, self.out_q = spawn(config)
        self.pump_task = asyncio.create_task(self.pump())

    async def stop(self):
        self.pump_task.cancel()
        with contextlib.suppress(Exception):
            self.cmd_q.put(dict(cmd="quit"))
        self.proc.join(2)
        if self.proc.is_alive():
            self.proc.terminate()

    def send(self, cmd):
        self.cmd_q.put(cmd)

    async def pump(self):
        loop = asyncio.get_running_loop()
        while True:
            try:
                msg = await loop.run_in_executor(None, self._get)
            except asyncio.CancelledError:
                raise
            if msg is None:
                continue
            t = msg["type"]
            if t == "status":
                self.latest_status = msg
                await self.broadcast_text(json.dumps(json_safe(msg)))
            elif t == "frame":
                self.latest_frame = msg
                await self.broadcast_bytes(encode_frame(msg))
            elif t == "config":
                fut = self.pending.pop(msg.get("req"), None)
                if fut is not None and not fut.done():
                    fut.set_result(msg)
            elif t == "error":
                print("worker error:\n" + msg["text"], file=sys.stderr)
                await self.broadcast_text(json.dumps(dict(type="error", text=msg["text"])))

    def _get(self):
        try:
            return self.out_q.get(timeout=0.25)
        except queue.Empty:
            return None

    async def broadcast_text(self, text):
        dead = []
        for ws in list(self.clients):
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)

    async def broadcast_bytes(self, data):
        dead = []
        for ws in list(self.clients):
            try:
                await ws.send_bytes(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)

    async def get_config(self, timeout=5.0):
        """Ask the worker for its full current configuration."""
        req = uuid.uuid4().hex
        fut = asyncio.get_running_loop().create_future()
        self.pending[req] = fut
        self.send(dict(cmd="get_config", req=req))
        try:
            msg = await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            self.pending.pop(req, None)
            raise HTTPException(504, "worker did not answer (is a long update running?)") from None
        spins = unpack_spins(msg["spins"], msg["L"])
        return spins, msg["meta"]


def encode_frame(msg):
    header = dict(type="frame", L=msg["L"], T=msg["T"], phase=msg["phase"], mc_time=msg["mc_time"],
                  mask="mask" in msg)
    h = json.dumps(header).encode()
    return h + b"\n" + msg["spins"] + (msg.get("mask") or b"")


hub = Hub()


@asynccontextmanager
async def lifespan(app):
    hub.start(app.state.initial)
    yield
    await hub.stop()


app = FastAPI(title="2D Ising Monte Carlo lab", version=__version__, lifespan=lifespan)
app.state.initial = dict(INITIAL)
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


# ------------------------------------------------------------------ websocket
ALLOWED_CMDS = {"configure", "set_T", "set_algorithm", "start", "pause", "reset", "phase", "clear_stats",
                "options", "step"}


@app.websocket("/ws")
async def websocket(ws: WebSocket):
    await ws.accept()
    hub.clients.add(ws)
    try:
        if hub.latest_status:
            await ws.send_text(json.dumps(json_safe(hub.latest_status)))
        if hub.latest_frame:
            await ws.send_bytes(encode_frame(hub.latest_frame))
        while True:
            text = await ws.receive_text()
            try:
                cmd = json.loads(text)
            except json.JSONDecodeError:
                continue
            if cmd.get("cmd") in ALLOWED_CMDS:
                hub.send(cmd)
    except WebSocketDisconnect:
        pass
    finally:
        hub.clients.discard(ws)


# ----------------------------------------------------------------- REST: state
@app.get("/api/state")
def state():
    return json_safe(hub.latest_status or {})


@app.get("/api/exact")
def exact(n: int = 200):
    """Onsager reference curves for the infinite lattice."""
    T = np.linspace(0.8, 4.0, n)
    return dict(Tc=TC, T=T.tolist(), e=energy_per_site(T).tolist(), m=magnetization(T).tolist(),
                xi=np.nan_to_num(np.minimum(correlation_length(T), 1e6), nan=0.0).tolist())


# ---------------------------------------------------------------- REST: files
def safe_name(name):
    """A plain file name: letters, digits, ``._+-``, not starting with a dot (no paths)."""
    if not re.fullmatch(r"[A-Za-z0-9_+-][A-Za-z0-9._+-]{0,119}", name or ""):
        raise HTTPException(400, "bad name")
    return name


def _load_saved(name):
    """A configuration from data/configs by name; 404 if there is none."""
    try:
        return load_config(CONFIG_DIR / safe_name(name))
    except FileNotFoundError:
        raise HTTPException(404, f"no saved configuration {name!r}") from None


@app.get("/api/configs")
def configs():
    return json_safe(list_configs(CONFIG_DIR))


class SaveReq(BaseModel):
    name: str | None = None
    note: str | None = None


@app.post("/api/save")
async def save(req: SaveReq):
    spins, meta = await hub.get_config()
    if req.note:
        meta["note"] = req.note
    meta["status"] = f"saved from the live simulation (phase: {meta.get('phase')})"
    name = req.name or f"live_L{meta['L']}_T{meta['T_over_Tc']:.3f}Tc_{time.strftime('%Y%m%d-%H%M%S')}"
    path = save_config(CONFIG_DIR / safe_name(name), spins, meta)
    return dict(name=path.name[:-4], meta=meta)


class LoadReq(BaseModel):
    name: str
    algorithm: str | None = None


@app.post("/api/load")
def load(req: LoadReq):
    spins, meta = _load_saved(req.name)
    hub.send(dict(cmd="load", spins=pack_spins(spins), L=spins.shape[0], meta=meta, name=req.name,
                  algorithm=req.algorithm or meta.get("algorithm", "wolff")))
    return dict(ok=True, meta=meta)


def _get_spins(source):
    """'current' -> latest frame from the worker, else a saved configuration name."""
    if source in (None, "", "current"):
        fr = hub.latest_frame
        if fr is None:
            raise HTTPException(404, "no live configuration yet")
        spins = unpack_spins(fr["spins"], fr["L"])
        meta = dict(hub.latest_status or {})
        meta = {k: meta.get(k) for k in ("L", "T", "T_over_Tc", "periodic", "seed", "init", "algorithm", "phase",
                                         "mc_time", "mc_unit", "source")}
        meta["origin"] = "live simulation"
        return spins, meta
    spins, meta = _load_saved(source)
    meta["origin"] = f"saved configuration {source}"
    return spins, meta


@app.get("/api/config/{name}/spins")
def config_spins(name: str):
    spins, meta = _get_spins(name)
    return Response(content=json.dumps(dict(L=spins.shape[0], meta=meta)).encode() + b"\n" + pack_spins(spins),
                    media_type="application/octet-stream")


@app.get("/api/config/{name}/image.png")
def config_image(name: str, scale: int = 1):
    spins, _ = _get_spins(name)
    scale = max(1, min(scale, 8, 4096 // spins.shape[0]))       # at most 4096 x 4096 pixels
    img = render_original(spins, None, scale=scale, background=(255, 255, 255, 255))
    buf = io.BytesIO()
    Image.fromarray(img).save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")


# ------------------------------------------------------------ REST: coarse grain
class CoarseReq(BaseModel):
    source: str = "current"
    b: int = 3
    levels: int = 3


@app.post("/api/coarse")
def coarse(req: CoarseReq):
    spins, meta = _get_spins(req.source)
    b = max(2, min(req.b, 8))
    levels = block_spin_levels(spins, b, max(1, min(req.levels, 6)), seed=0)
    return dict(b=b, rule="majority rule" + (" (ties broken randomly)" if b % 2 == 0 else " (odd block, no ties)"),
                meta=meta,
                levels=[dict(L=int(x.shape[0]), spins=base64.b64encode(pack_spins(x)).decode()) for x in levels])


# ------------------------------------------------------------- REST: conformal
class MapSpec(BaseModel):
    name: str = "power"
    params: dict = {}


class ExportReq(BaseModel):
    source: str = "current"
    map: MapSpec = MapSpec()
    label: str | None = None
    pixels_per_cell: float = 1.5
    supersample: int | None = None      # None: chosen from the least magnified cell
    grid_every: int | None = None
    figure: bool = True


@app.post("/api/conformal/export")
def conformal_export(req: ExportReq):
    spins, meta = _get_spins(req.source)
    try:
        cmap = make_map(req.map.name, **req.map.params)
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, str(e)) from e
    FIG_DIR.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    default = f"conformal_{cmap.name}_L{spins.shape[0]}_T{meta.get('T_over_Tc', 0):.3f}Tc_{stamp}"
    label = safe_name(req.label) if req.label else default
    prefix = FIG_DIR / label
    ss = None if req.supersample is None else max(1, min(req.supersample, 4))
    info = save_pair_pngs(spins, cmap, prefix, meta, req.pixels_per_cell, ss, req.grid_every)
    files = [f"{label}_original.png", f"{label}_mapped.png", f"{label}.json"]
    if req.figure:
        fig = pair_figure(spins, cmap, temperature_label(float(meta.get("T", TC))), req.grid_every)
        fig.savefig(prefix.with_name(label + "_figure.png"), dpi=200)
        files.append(f"{label}_figure.png")
    return dict(label=label, files=files, info=info)


class CompareReq(BaseModel):
    sources: list[str]
    map: MapSpec = MapSpec()
    label: str | None = None
    grid_every: int | None = None
    pixels_per_cell: float = 1.5


@app.post("/api/conformal/compare")
def conformal_compare(req: CompareReq):
    rows = []
    metas = []
    for src in req.sources[:4]:
        spins, meta = _get_spins(src)
        rows.append((spins, temperature_label(float(meta.get("T", TC)))))
        metas.append(meta)
    try:
        cmap = make_map(req.map.name, **req.map.params)
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, str(e)) from e
    FIG_DIR.mkdir(exist_ok=True)
    label = safe_name(req.label) if req.label else f"comparison_{cmap.name}_{time.strftime('%Y%m%d-%H%M%S')}"
    fig = comparison_figure(rows, cmap, req.grid_every)
    fig.savefig(FIG_DIR / f"{label}.png", dpi=200)
    (FIG_DIR / f"{label}.json").write_text(json.dumps(dict(map=cmap.describe(), samples=metas,
                                                            grid_every=req.grid_every), indent=2))
    return dict(label=label, files=[f"{label}.png", f"{label}.json"])


@app.get("/figures/{fname}")
def figure_file(fname: str):
    p = FIG_DIR / safe_name(fname)
    if not p.is_file():
        raise HTTPException(404)
    return FileResponse(p)


@app.get("/api/figures")
def figures_list():
    FIG_DIR.mkdir(exist_ok=True)
    return sorted([p.name for p in FIG_DIR.iterdir() if p.suffix in (".png", ".json")], reverse=True)


# ----------------------------------------------------------- REST: correlation
@app.get("/api/correlation/precomputed")
def corr_list():
    out = []
    if CORR_DIR.exists():
        for p in sorted(CORR_DIR.glob("*.json")):
            with contextlib.suppress(json.JSONDecodeError):
                out.append(dict(name=p.stem, meta=json.loads(p.read_text())))
    return json_safe(out)


class CorrFitReq(BaseModel):
    name: str
    kind: str = "auto"       # power | exp
    rmin: float | None = None
    rmax: float | None = None
    oz: bool = True
    subtract: str | None = None


@app.post("/api/correlation/precomputed")
def corr_get(req: CorrFitReq):
    p = CORR_DIR / (safe_name(req.name) + ".npz")
    if not p.exists():
        raise HTTPException(404)
    with np.load(p) as f:
        r = f["r"]; G = f["G"]; err = f["err"]; C = f["C"]; Gc = f["G_chains"]; meta = json.loads(str(f["meta"]))
        m = f["m"]
    sub = req.subtract or meta.get("subtract", "mean")
    if sub == "auto":
        sub = default_subtraction(meta["T"])
    if sub != meta.get("subtract"):
        # stored G_chains = C_chains - const_orig; re-subtract with the requested convention
        const_orig = float((C - G)[0])
        const = (m.mean() ** 2) if sub == "mean" else (np.abs(m).mean() ** 2 if sub == "abs" else 0.0)
        Gc = Gc + const_orig - const
        G = C - const
    jack = leave_one_out_means(Gc)
    kind = req.kind
    if kind == "auto":
        kind = default_fit_kind(meta["T"])
    L = meta["L"]
    rmin, rmax = default_fit_range(kind, L, meta["T"], req.rmin or None, req.rmax or None)
    rmax = min(rmax, L // 2)
    if kind == "power":
        fit = fit_power_law(r, G, err, rmin, rmax, jackknife=jack)
    else:
        fit = fit_exponential(r, G, err, rmin, rmax, jackknife=jack, prefactor=exp_prefactor(meta["T"], req.oz))
    return json_safe(dict(name=req.name, meta=meta, r=r, G=G, err=np.nan_to_num(err), C=C, subtract=sub,
                          fit=fit, fit_kind=kind))


# ------------------------------------------------------------------ REST: demo
class DemoReset(BaseModel):
    L: int = 12
    T: float = Field(TC, gt=0, le=1000)
    seed: int = 0
    init: str = "random"
    periodic: bool = True


class DemoStep(BaseModel):
    site: list[int] | None = None


class DemoRun(BaseModel):
    n: int = 100


@app.get("/api/demo")
def demo_state():
    return hub.demo.state()


@app.post("/api/demo/reset")
def demo_reset(req: DemoReset):
    hub.demo.reset(max(3, min(req.L, 64)), req.T, req.seed, req.init, req.periodic)
    return hub.demo.state()


@app.post("/api/demo/T")
def demo_T(req: DemoReset):
    hub.demo.set_T(req.T)
    return hub.demo.state()


@app.post("/api/demo/step")
def demo_step(req: DemoStep):
    hub.demo.step(req.site)
    return hub.demo.state()


@app.post("/api/demo/run")
def demo_run(req: DemoRun):
    hub.demo.run(max(1, min(req.n, 10_000_000)))
    return hub.demo.state()


# ----------------------------------------------------------------------- main
def main(argv=None):
    import uvicorn
    ap = argparse.ArgumentParser(prog="ising-lab", description="2D Ising Monte Carlo lab: web server")
    ap.add_argument("--host", default="127.0.0.1",
                    help="interface to listen on (default 127.0.0.1; 0.0.0.0 serves other machines on the network)")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--L", type=int, default=256, help="initial lattice size")
    ap.add_argument("--T", type=float, default=None, help="initial temperature in units of J/k_B (default Tc)")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = ap.parse_args(argv)
    app.state.initial = dict(INITIAL, L=a.L, T=a.T if a.T is not None else TC)
    shown = "127.0.0.1" if a.host in ("0.0.0.0", "::") else a.host
    print(f"2D Ising lab {__version__}: open http://{shown}:{a.port}  (Ctrl+C to stop)", file=sys.stderr)
    # uvicorn shuts down gracefully on SIGTERM and then re-raises the signal, which would end the
    # interpreter without multiprocessing's exit handlers (the worker queues' semaphores would be
    # reported as leaked); with this handler in place the re-raised signal becomes a normal exit
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
