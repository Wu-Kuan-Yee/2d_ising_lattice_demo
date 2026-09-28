"""REST and WebSocket API of the web server, with the real worker process behind it."""
import json
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

import server.app as app_module
from server.app import INITIAL, app
from server.worker import unpack_spins

pytestmark = pytest.mark.slow
SHIPPED = "L512_T1.000Tc_seed1"


def wait_for(predicate, timeout=60.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        value = predicate()
        if value:
            return value
        time.sleep(0.05)
    raise TimeoutError("condition not reached")


@pytest.fixture(scope="module")
def client():
    app.state.initial = dict(INITIAL, L=32)
    with TestClient(app) as c:
        wait_for(lambda: c.get("/api/state").json().get("L") == 32 and app_module.hub.latest_frame)
        yield c
    app.state.initial = dict(INITIAL)


@pytest.fixture
def tmp_dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "FIG_DIR", tmp_path / "figures")
    monkeypatch.setattr(app_module, "CONFIG_DIR", tmp_path / "configs")
    return tmp_path


def test_page_and_static_files(client):
    r = client.get("/")
    assert r.status_code == 200 and "2D Ising" in r.text
    for f in ("app.js", "style.css", "conformal_maps.js", "vendor/plotly-basic.min.js"):
        assert client.get(f"/static/{f}").status_code == 200


def test_exact_curves(client):
    d = client.get("/api/exact", params=dict(n=50)).json()
    assert abs(d["Tc"] - 2.269185314) < 1e-8 and len(d["T"]) == len(d["e"]) == len(d["m"]) == len(d["xi"]) == 50


def test_websocket_stream_and_commands(client):
    with client.websocket_connect("/ws") as ws:
        first = [ws.receive() for _ in range(2)]      # latest status (text) and frame (bytes) on connect
        status = json.loads(next(m["text"] for m in first if m.get("text")))
        frame = next(m["bytes"] for m in first if m.get("bytes"))
        assert status["type"] == "status" and status["L"] == 32
        head, _, body = frame.partition(b"\n")
        assert json.loads(head)["L"] == 32 and len(body) == 32 * 32 // 8
        ws.send_text(json.dumps(dict(cmd="set_T", T=3.0)))
        ws.send_text(json.dumps(dict(cmd="not_a_command")))      # ignored
        ws.send_text("not json")                                  # ignored
        wait_for(lambda: client.get("/api/state").json()["T"] == 3.0)
        ws.send_text(json.dumps(dict(cmd="step", n=5)))
        wait_for(lambda: client.get("/api/state").json()["mc_time"] >= 5)


def test_shipped_configs_coarse_and_images(client):
    names = [c["name"] for c in client.get("/api/configs").json()]
    assert SHIPPED in names
    r = client.post("/api/coarse", json=dict(source=SHIPPED, b=3, levels=2)).json()
    assert [lv["L"] for lv in r["levels"]] == [512, 170, 56] and "no ties" in r["rule"]
    png = client.get(f"/api/config/{SHIPPED}/image.png").content
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    raw = client.get(f"/api/config/{SHIPPED}/spins").content
    head, _, body = raw.partition(b"\n")
    meta = json.loads(head)
    spins = unpack_spins(body, meta["L"])
    assert spins.shape == (512, 512) and abs(spins.mean() - meta["meta"]["magnetization"]) < 1e-12


def test_bad_names_are_rejected(client):
    for name in ("..", "../x", ".hidden", "a/b", ""):
        assert client.post("/api/load", json=dict(name=name)).status_code in (400, 404)
    for name in ("%2E%2E", ".hidden", "missing.png"):     # (a literal /.. would be resolved by the client)
        assert client.get(f"/figures/{name}").status_code in (400, 404)
    assert client.get("/api/config/nope/spins").status_code == 404
    assert client.post("/api/load", json=dict(name="nope")).status_code == 404
    assert client.post("/api/correlation/precomputed", json=dict(name="nope")).status_code == 404


def test_save_and_load_roundtrip(client, tmp_dirs):
    r = client.post("/api/save", json=dict(name="test_save", note="from the tests")).json()
    assert r["name"] == "test_save" and r["meta"]["note"] == "from the tests"
    assert (tmp_dirs / "configs" / "test_save.npz").exists() and (tmp_dirs / "configs" / "test_save.json").exists()
    assert client.post("/api/load", json=dict(name="test_save")).json()["ok"]
    wait_for(lambda: "loaded: test_save" in client.get("/api/state").json()["source"])


def test_conformal_export_and_compare(client, tmp_dirs):
    spec = dict(name="inversion", params=dict(d=0.5))
    r = client.post("/api/conformal/export", json=dict(source="current", map=spec, label="t_pair")).json()
    assert r["files"] == ["t_pair_original.png", "t_pair_mapped.png", "t_pair.json", "t_pair_figure.png"]
    for f in r["files"]:
        assert (tmp_dirs / "figures" / f).stat().st_size > 0
    info = json.loads((tmp_dirs / "figures" / "t_pair.json").read_text())
    assert info["map"]["name"] == "inversion" and info["geometry"]["supersample"] >= 1
    assert client.get("/figures/t_pair_mapped.png").content[:4] == b"\x89PNG"
    r = client.post("/api/conformal/compare", json=dict(sources=["current", "current"], map=spec, label="t_cmp"))
    assert r.json()["files"] == ["t_cmp.png", "t_cmp.json"]
    bad = dict(source="current", map=dict(name="inversion", params=dict(d=0)))
    assert client.post("/api/conformal/export", json=bad).status_code == 400


def test_precomputed_correlation_tables(client):
    names = [c["name"] for c in client.get("/api/correlation/precomputed").json()]
    assert "L512_T1.000Tc" in names and "L512_T1.100Tc" in names
    crit = client.post("/api/correlation/precomputed", json=dict(name="L512_T1.000Tc")).json()
    assert crit["fit_kind"] == "power" and abs(crit["fit"]["eta"] - 0.25) < 0.03 and crit["fit"]["eta_err"] > 0
    hot = client.post("/api/correlation/precomputed", json=dict(name="L512_T1.100Tc")).json()
    assert hot["fit_kind"] == "exp" and abs(hot["fit"]["xi"] / hot["meta"]["xi_exact_infinite"] - 1) < 0.05
    cold = client.post("/api/correlation/precomputed", json=dict(name="L512_T0.900Tc", subtract="auto")).json()
    assert cold["subtract"] == "abs" and cold["fit"]["prefactor"] == 2.0
    assert np.isfinite(cold["G"]).all()


def test_single_flip_demo(client):
    s = client.post("/api/demo/reset", json=dict(L=5, T=2.0, seed=3, init="up", periodic=False)).json()
    assert s["L"] == 5 and s["energy"] == -40 and s["magnetization"] == 1.0
    s = client.post("/api/demo/step", json=dict(site=[0, 0])).json()
    last = s["last"]
    assert (last["i"], last["j"], last["h"], last["dE"]) == (0, 0, 2, 4) and len(last["neighbours"]) == 2
    assert np.isclose(last["p"], np.exp(-4 / 2.0)) and last["accepted"] == (last["u"] < last["p"])
    s = client.post("/api/demo/run", json=dict(n=100)).json()
    assert s["attempts"] == 101 and s["last"] is None
    assert client.post("/api/demo/T", json=dict(T=0)).status_code == 422
