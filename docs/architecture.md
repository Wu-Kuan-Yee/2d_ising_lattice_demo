# Architecture

## Processes

```
browser  ──HTTP/WebSocket──  server process (FastAPI, uvicorn)  ──queues──  worker process
 web/*.js                      server/app.py                              server/worker.py
                               server/demo.py (scene 1 lattice)           one IsingSampler (ising/)
```

* **Worker** (`server/worker.py`).  It owns the single live Markov chain and runs in its own process
  (multiprocessing, `spawn`), so heavy MC work never blocks the web server.  Its loop is:
  1. read commands from `cmd_q`;
  2. if running, do one *chunk* of MC work;
  3. measure $e$ and $m$;
  4. push `status` messages (10 Hz) and `frame` messages (20 Hz) to `out_q`.

  Chunks during **equilibration** are bounded by wall time (about 35 ms).  For Wolff the bound is a
  budget of flipped sites, because the cost of one cluster flip varies by orders of magnitude.
  Chunks during **sampling** run exactly `sample_units` MC units, an interval fixed when sampling
  starts, and one measurement follows each chunk.  Statistics are only collected in the sampling
  phase.
* **Server** (`server/app.py`).  The `Hub` starts the worker at start-up.  It relays commands from
  WebSocket clients and broadcasts the worker's messages to all of them.  It also answers the REST
  calls.  Heavy REST work (coarse graining, conformal export, fits of precomputed tables) runs in
  the server process on data read from files or from the latest frame, never on the live chain.
* **Scene 1** uses a small `DemoLattice` inside the server process; its steps are synchronous
  REST calls.
* **Browser** (`web/`).  `app.js` holds the WebSocket connection, the shared state, lattice drawing
  and the simulation controls.  Each `scene_*.js` subscribes to the `status`, `frame`, `scene` and
  `configs` events.  `conformal_maps.js` renders the conformal preview client-side; the map
  definitions mirror `ising/conformal.py`, which `tests/test_web_maps.py` checks.

The `ising` package is independent of the web code and is what the scripts use.

## WebSocket `/ws`

**Server → client.**
* Text messages are JSON:
  - `{"type": "status", ...}` carries the chain parameters, the MC clock, `e`, `m`, the phase,
    rates, the last cluster size, a summary of the statistics, the last 600 points of the time
    series and, when enabled, `corr` (the live $G(r)$ with its fit);
  - `{"type": "error", "text": ...}` reports a worker exception.
* Binary messages are frames: a JSON header line
  `{"type": "frame", "L", "T", "phase", "mc_time", "mask"}`, a newline, then the spins packed
  8 per byte (row-major, most significant bit first, 1 = up).  If `mask` is true, a second bit
  plane with the last flipped Wolff cluster follows.

**Client → server** (JSON text).  Every message has the form `{"cmd": ..., ...}`.

| `cmd` | fields | effect |
| --- | --- | --- |
| `configure` | `L` (2–4096), `T`, `periodic`, `seed`, `init`, `algorithm` | new chain; back to equilibration |
| `set_T` | `T` > 0 | new temperature; back to equilibration |
| `set_algorithm` | `algorithm` (`wolff` \| `metropolis`) | switch the update |
| `start`, `pause` | | run or stop the chain |
| `step` | `n` (1–1000) | `n` MC units while paused (a single Wolff step reports its cluster) |
| `reset` | `seed`, `init` | fresh configuration; back to equilibration |
| `phase` | `phase` (`sampling` \| `equilibrating`) | enter or leave the sampling phase |
| `clear_stats` | | drop the statistics |
| `options` | `accumulate_corr`, `corr_subtract`, `fit_kind`, `fit_rmin`, `fit_rmax`, `fit_oz`, `highlight_cluster`, `speed` | display and measurement options |

Unknown commands are ignored; invalid values produce an `error` message.

## REST API

| method and path | purpose |
| --- | --- |
| `GET /` , `GET /static/...` | the page and its assets |
| `GET /api/state` | latest status message |
| `GET /api/exact?n=200` | Onsager $e(T)$, $m(T)$, $\xi(T)$ on a grid |
| `GET /api/configs` | saved configurations in `data/configs` with metadata |
| `POST /api/save` `{name?, note?}` | save the live configuration |
| `POST /api/load` `{name, algorithm?}` | load a saved configuration into the live chain |
| `GET /api/config/{name}/spins` | packed spins (`current` = latest live frame) |
| `GET /api/config/{name}/image.png?scale=1` | PNG of a configuration |
| `POST /api/coarse` `{source, b, levels}` | majority-rule block spins |
| `POST /api/conformal/export` `{source, map, label?, pixels_per_cell, supersample?, grid_every?, figure}` | full-resolution PNG pair (+ figure) to `figures/` |
| `POST /api/conformal/compare` `{sources, map, label?, grid_every?}` | 2 × 2 comparison figure |
| `GET /api/figures`, `GET /figures/{file}` | list and serve exported pictures |
| `GET /api/correlation/precomputed` | available $G(r)$ tables |
| `POST /api/correlation/precomputed` `{name, kind, rmin?, rmax?, oz, subtract?}` | a table with a fit |
| `GET /api/demo`, `POST /api/demo/{reset,T,step,run}` | the scene-1 lattice |

File names in requests must be plain names: letters, digits and `._+-`, not starting with a dot.
The server listens on 127.0.0.1 unless started with `--host`, and it has no authentication.

## Configuration file format

`save_config` writes `<name>.npz` with two arrays: `spins` (int8, $L\times M$, ±1; $M=L$ for the
square lattice) and `meta` (the JSON metadata as a string).  It also writes a readable `<name>.json`
copy of the metadata.  The
`format` field is `ising-config-v1`.  Correlation tables are `.npz` files with `r`, `G`, `err`,
`C`, `G_chains`, `m`, `e` and `meta`, plus a `.json` summary.
