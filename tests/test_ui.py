"""Browser smoke test: every scene loads and reacts, and the page raises no JavaScript errors.

Needs the optional ``ui`` extra and a browser (``pip install -e ".[ui]"`` and
``python -m playwright install chromium``); skipped otherwise.  Starts the real server.
"""
import contextlib
import json
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

pytestmark = [pytest.mark.ui, pytest.mark.slow]
sync_api = pytest.importorskip("playwright.sync_api")


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def base_url():
    port = _free_port()
    proc = subprocess.Popen([sys.executable, "-m", "server.app", "--port", str(port), "--L", "64"],
                            cwd=pathlib.Path(__file__).resolve().parents[1],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    url = f"http://127.0.0.1:{port}"
    t0 = time.time()
    while True:
        with contextlib.suppress(OSError, ValueError):
            state = json.load(urllib.request.urlopen(url + "/api/state", timeout=1))
            if state.get("L") == 64:
                break
        if proc.poll() is not None or time.time() - t0 > 60:
            proc.kill()
            pytest.fail("server did not start:\n" + (proc.stderr.read() if proc.stderr else ""))
        time.sleep(0.2)
    yield url
    proc.terminate()
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(10)


@pytest.fixture(scope="module")
def page(base_url):
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:  # no browser installed
            pytest.skip(f"chromium not available: {e}")
        pg = browser.new_page(viewport=dict(width=1440, height=900), locale="en-US")
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and pg.errors.append(m.text))
        pg.goto(base_url)
        pg.wait_for_function("document.getElementById('st-conn').textContent === 'connected'")
        yield pg
        browser.close()


def test_scene1_single_flip(page):
    page.click("#demo-step")
    page.wait_for_function("document.getElementById('demo-detail').textContent.includes('ΔE = 2 s h')")
    page.click("#demo-canvas", position=dict(x=25, y=25))          # a click flips (or tries) that site
    page.wait_for_function("document.getElementById('demo-detail').textContent.includes('row 0, col 0')")


def test_scene2_temperature_presets_run_and_sampling(page):
    page.click("#tabs button[data-scene=phase]")
    page.click("#simpanel button[data-t='1.5']")
    page.wait_for_function("Math.abs(App.state.status.T_over_Tc - 1.5) < 1e-6")
    page.click("#simpanel button[data-t='1.0']")
    page.wait_for_function("Math.abs(App.state.status.T_over_Tc - 1.0) < 1e-6")
    page.select_option("#L-select", "128")
    page.click("#btn-apply")
    page.wait_for_function("App.state.status.L === 128")
    page.click("#btn-start")
    page.wait_for_function("App.state.status.running && App.state.status.mc_time > 20")
    page.click("#btn-sampling")
    page.wait_for_function("App.state.status.phase === 'sampling' && App.state.status.stats.n > 5")
    page.wait_for_function("(document.querySelector('#plot-hist .gtitle') || {}).textContent"
                           "?.includes('distribution of m over')")


def test_scene3_correlation_plot(page):
    page.click("#tabs button[data-scene=corr]")
    page.wait_for_function("App.state.status.corr && App.state.status.corr.n_samples >= 2", timeout=30000)
    page.wait_for_function("document.getElementById('corr-readout').textContent.includes('power-law fit')")
    page.select_option("#corr-precomputed", "L512_T1.000Tc")
    page.wait_for_function("document.getElementById('corr-readout').textContent.includes('PRECOMPUTED')")


def test_scene4_coarse_graining(page):
    page.click("#tabs button[data-scene=coarse]")
    page.wait_for_function("document.querySelectorAll('#coarse-panels canvas').length >= 3")
    assert "majority rule" in page.text_content("#coarse-info")


def test_scene5_conformal_picture(page):
    page.click("#tabs button[data-scene=conformal]")
    page.wait_for_function("document.getElementById('conf-readout').textContent.includes('|f′| ranges')")
    painted = page.evaluate("""() => { const c = document.getElementById('conf-mapped');
        const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
        let n = 0; for (let k = 3; k < d.length; k += 4) if (d[k] > 0) n++; return n / (c.width * c.height); }""")
    assert 0.2 < painted < 0.95                      # the notched half-disc, not an empty or full canvas
    page.select_option("#conf-map", "power")
    page.wait_for_function("document.getElementById('conf-readout').textContent.includes('w = z^2')")
    page.click("#btn-pause")


def test_language_switch(page):
    page.select_option("#lang-select", "zh")
    page.wait_for_function("document.getElementById('st-conn').textContent === '已连接'")
    assert "晶格与单次翻转" in page.text_content("#tabs")
    # a language switch reloads the page but stays on the scene that was open
    assert page.evaluate("document.querySelector('#tabs button.active').dataset.scene") == "conformal"
    page.select_option("#lang-select", "en")
    page.wait_for_function("document.getElementById('st-conn').textContent === 'connected'")
    assert "Lattice" in page.text_content("#tabs")
    assert page.evaluate("document.querySelector('#tabs button.active').dataset.scene") == "conformal"


def test_no_javascript_errors(page):
    assert page.errors == []
