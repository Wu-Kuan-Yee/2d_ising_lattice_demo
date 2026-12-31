"""Browser smoke test for the static GitHub Pages demo in ``docs/``.

Serves ``docs/`` with a plain HTTP server (no Python backend) and drives all five
scenes in headless Chromium.  Needs the optional ``ui`` extra and a browser
(``pip install -e ".[ui]"`` and ``python -m playwright install chromium``); skipped otherwise.
"""
import contextlib
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

pytestmark = [pytest.mark.ui, pytest.mark.slow]
sync_api = pytest.importorskip("playwright.sync_api")

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def base_url():
    port = _free_port()
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--directory", str(ROOT / "docs")],
                            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    url = f"http://127.0.0.1:{port}/"
    t0 = time.time()
    while True:
        with contextlib.suppress(OSError, ValueError):
            urllib.request.urlopen(url, timeout=1).read(16)
            break
        if proc.poll() is not None or time.time() - t0 > 30:
            proc.kill()
            pytest.fail("static site did not start:\n" + (proc.stderr.read() if proc.stderr else ""))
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
        pg = browser.new_page(viewport=dict(width=1440, height=950), locale="en-US")
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and pg.errors.append(m.text))
        pg.goto(base_url)
        pg.wait_for_function("document.getElementById('st-phase').textContent !== '–'")
        yield pg
        browser.close()


def test_scene1_single_flip(page):
    page.click("#demo-step")
    page.wait_for_function("document.getElementById('demo-detail').textContent.includes('ΔE = 2 s h')")
    page.click("#demo-canvas", position=dict(x=25, y=25))
    page.wait_for_function("document.getElementById('demo-detail').textContent.includes('row 0, col 0')")


def test_scene2_live_chain_and_sampling(page):
    page.click("#tabs button[data-scene=phase]")
    page.click("#btn-sampling")
    page.wait_for_function("Site.Chain.phase === 'sampling' && Site.Chain.stats.n > 3", timeout=30000)
    page.click("#btn-pause")
    page.wait_for_function("(document.querySelector('#plot-hist .gtitle') || {}).textContent"
                           "?.includes('distribution of m over')", timeout=15000)
    assert page.evaluate("Site.Chain.sim.L") == 128


def test_scene3_precomputed_correlation(page):
    page.click("#tabs button[data-scene=corr]")
    page.wait_for_function(
        "document.getElementById('corr-readout').textContent.includes('precomputed power-law fit')", timeout=15000)
    page.select_option("#corr-dataset", "L64_T1.100Tc")
    page.wait_for_function(
        "document.getElementById('corr-readout').textContent.includes('precomputed exponential fit')")
    page.select_option("#corr-axes", "loglog")


def test_scene4_coarse_graining(page):
    page.click("#tabs button[data-scene=coarse]")
    page.wait_for_function("document.querySelectorAll('#coarse-panels canvas').length >= 3")
    assert "majority rule" in page.text_content("#coarse-info")


def test_scene5_conformal_map_and_presets(page):
    page.click("#tabs button[data-scene=conformal]")
    page.wait_for_function("document.getElementById('conf-readout').textContent.includes('|f′| ranges')", timeout=20000)
    page.wait_for_function("document.querySelectorAll('#conf-source option').length > 2")
    assert page.input_value("#conf-source") == "L1024_T1.000Tc_seed1"
    page.select_option("#conf-source", "current")
    page.wait_for_function("document.getElementById('conf-orig-cap').textContent.includes('live')")
    page.select_option("#conf-map", "power")
    page.wait_for_function("document.getElementById('conf-readout').textContent.includes('w = z^2')")


def test_language_switch_keeps_scene(page):
    page.select_option("#lang-select", "zh")
    page.wait_for_function("document.documentElement.lang === 'zh-CN'")
    assert "共形映射" in page.text_content("#tabs")
    assert page.evaluate("document.querySelector('#tabs button.active').dataset.scene") == "conformal"
    page.select_option("#lang-select", "en")
    page.wait_for_function("document.documentElement.lang === 'en'")
    assert "Conformal map" in page.text_content("#tabs")
    assert page.evaluate("document.querySelector('#tabs button.active').dataset.scene") == "conformal"


def test_no_javascript_errors(page):
    assert page.errors == []
