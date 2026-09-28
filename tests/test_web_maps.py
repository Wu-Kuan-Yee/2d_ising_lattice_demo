"""The browser renderer (web/conformal_maps.js) and ising/conformal.py implement the same maps."""
import json
import pathlib
import shutil
import subprocess

import numpy as np
import pytest

from ising.conformal import make_map

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

CASES = [("inversion", dict(d=0.5)), ("inversion", dict(d=1.7)), ("power", dict(a=0.5, p=2.0)),
         ("power", dict(a=0.3, p=2.5)), ("exp", dict(s=2.5)), ("mobius", dict(c_re=0.5, c_im=-0.2))]

RUNNER = """
const fs = require('fs');
global.window = {};
eval(fs.readFileSync(process.argv[1], 'utf8'));
const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = cases.map(c => {
  const m = window.ConformalMaps.make(c.name, c.params);
  return { x0: m.x0, y0: m.y0, valid: m.valid(),
           fwd: c.z.map(p => m.forward(p[0], p[1])),
           inv: c.w.map(p => m.inverse(p[0], p[1])),
           mag: c.z.map(p => m.mag(p[0], p[1])),
           inside: c.z.map(p => m.inDomain(p[0], p[1])) };
});
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_js_maps_match_python():
    rng = np.random.default_rng(0)
    payload, maps = [], []
    for name, params in CASES:
        m = make_map(name, **params)
        z = (m.x0 + rng.random(200)) + 1j * (m.y0 + rng.random(200))
        z = z[m.in_domain(z)]
        w = m.forward(z)
        payload.append(dict(name=name, params=params, z=[[p.real, p.imag] for p in z], w=[[p.real, p.imag] for p in w]))
        maps.append((m, z, w))
    res = subprocess.run([NODE, "-e", RUNNER, str(ROOT / "web" / "conformal_maps.js")], input=json.dumps(payload),
                         capture_output=True, text=True, check=True)
    for (m, z, w), js in zip(maps, json.loads(res.stdout), strict=True):
        assert js["valid"] and (js["x0"], js["y0"]) == (m.x0, m.y0), m.name
        fwd = np.array([a + 1j * b for a, b in js["fwd"]])
        inv = np.array([a + 1j * b for a, b in js["inv"]])
        assert np.allclose(fwd, w, rtol=1e-12, atol=1e-12), m.name
        assert np.allclose(inv, z, rtol=1e-10, atol=1e-12), m.name
        assert np.allclose(js["mag"], m.magnification(z), rtol=1e-12), m.name
        assert all(js["inside"]), m.name
