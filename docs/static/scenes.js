// Static demo scenes 3-5: precomputed correlation explorer, coarse graining and conformal maps.
(function () {
  const { TC } = window.IsingLab;
  const $ = id => document.getElementById(id);
  const Site = window.Site;
  const { t, fmt, drawLattice } = { t: (k, v) => I18N.t(k, v), fmt: Site.fmt, drawLattice: Site.drawLattice };

  // =============================================================== scene 3: correlation data
  let CORR = null, CORR_ERROR = null;

  function populateDatasets() {
    const sel = $('corr-dataset');
    if (!sel) return;
    sel.innerHTML = CORR.map(c => `<option value="${Site.esc(c.name)}">${Site.esc(c.name)}</option>`).join('');
    const preferred = CORR.find(c => c.name === 'L512_T1.000Tc') || CORR[0];
    if (preferred) sel.value = preferred.name;
  }

  function corrPlot() {
    if (!CORR) return;
    const item = CORR.find(c => c.name === $('corr-dataset').value) || CORR[0];
    if (!item) return;
    const axes = $('corr-axes').value;
    const traces = [];
    const r = item.r, G = item.G, err = item.err;
    const keep = r.map((_, k) => k).filter(k => r[k] > 0 && (axes === 'linlin' || G[k] > 0));
    const name = I18N.t('s3.preName', { L: item.L, T: item.T_over_Tc.toFixed(3), n: `${item.n_chains}×${item.n_samples_per_chain}` });
    traces.push({ x: keep.map(k => r[k]), y: keep.map(k => G[k]), error_y: { type: 'data', array: keep.map(k => err[k]), visible: true, thickness: 1 },
      name, mode: 'markers', marker: { color: '#b5321f', size: 6 } });

    if ($('corr-show-fit').checked && item.fit) {
      const f = item.fit, xs = [];
      for (let rr = f.rmin; rr <= f.rmax + 1e-9; rr += 0.5) xs.push(rr);
      if (item.fit_kind === 'power') {
        traces.push({ x: xs, y: xs.map(x => f.A * Math.pow(x, -f.eta)), name: I18N.t('site.s3.fitName', { formula: 'A r^(−η)', rmin: f.rmin, rmax: f.rmax }),
          mode: 'lines', line: { color: '#b5321f', width: 2.5 } });
      } else if (item.fit_kind === 'exp') {
        const p = item.T > TC ? 0.5 : 2;
        traces.push({ x: xs, y: xs.map(x => f.A * Math.exp(-x / f.xi) * Math.pow(x, -p)), name: I18N.t('site.s3.fitName', { formula: `A r^(−${p}) e^(−r/ξ)`, rmin: f.rmin, rmax: f.rmax }),
          mode: 'lines', line: { color: '#b5321f', width: 2.5 } });
      }
    }

    // reference lines, normalised at the first point used for the fit (r >= 2)
    const k0 = r.findIndex((v, k) => v >= 2 && v > 0 && G[k] > 0);
    if (k0 >= 0) {
      const xs = r.filter(v => v >= r[k0] && v <= item.L / 2);
      if ($('corr-ref-power').checked && Math.abs(item.T / TC - 1) < 0.0005) {
        const A = G[k0] * Math.pow(r[k0], 0.25);
        traces.push({ x: xs, y: xs.map(x => A * Math.pow(x, -0.25)), name: I18N.t('s3.refPowerName'), mode: 'lines', line: { color: '#888', dash: 'dot', width: 1.5 } });
      }
      if ($('corr-ref-exp').checked && Math.abs(item.T / TC - 1) > 0.0005) {
        const xi = window.IsingLab.exactXi(item.T), p = item.T > TC ? 0.5 : 2;
        const A = G[k0] / (Math.exp(-r[k0] / xi) * Math.pow(r[k0], -p));
        traces.push({ x: xs, y: xs.map(x => A * Math.exp(-x / xi) * Math.pow(x, -p)),
          name: I18N.t('s3.refExpName', { p, xi: xi.toFixed(2), phase: item.T < TC ? I18N.t('s3.ordered') : '' }), mode: 'lines', line: { color: '#888', dash: 'dash', width: 1.5 } });
      }
    }

    // readout
    const sub = item.subtract === 'mean' ? I18N.t('site.s3.subMean') : item.subtract === 'abs' ? I18N.t('site.s3.subAbs') : I18N.t('site.s3.subNone');
    let txt = I18N.t('site.s3.meta', {
      L: item.L, T: item.T.toFixed(3), Tc: item.T_over_Tc.toFixed(3), nc: item.n_chains, ns: item.n_samples_per_chain,
      e: item.e_mean.toFixed(5), eErr: item.e_err.toFixed(5), eExact: item.e_exact_infinite.toFixed(5),
      mabs: item.mabs_mean.toFixed(4), mabsErr: item.mabs_err.toFixed(4), sub,
    });
    if (item.fit) {
      const f = item.fit;
      if (item.fit_kind === 'power') {
        txt += '\n' + I18N.t('site.s3.fitPower', { rmin: f.rmin, rmax: f.rmax, eta: fmt(f.eta, 4) });
      } else {
        txt += '\n' + I18N.t('site.s3.fitExp', { rmin: f.rmin, rmax: f.rmax, xi: fmt(f.xi, 3),
          xiExact: item.xi_exact_infinite == null ? '∞' : (+item.xi_exact_infinite).toFixed(3) });
      }
    } else {
      txt += '\n' + I18N.t('site.s3.noFit');
    }
    $('corr-readout').textContent = txt;

    // layout: linear or log y range from the positive points
    const vals = r.map((_, k) => G[k]).filter(v => v > 0);
    const lo = Math.max(vals.length ? Math.min(...vals) : 1e-3, 1e-7);
    const hi = vals.length ? Math.max(...vals) : 1;
    const layout = {
      margin: { l: 60, r: 20, t: 30, b: 60 }, font: { size: 12 }, paper_bgcolor: 'white', plot_bgcolor: 'white',
      legend: { orientation: 'h', x: 0, y: -0.14, xanchor: 'left', yanchor: 'top', font: { size: 11 } },
      title: { text: I18N.t('s3.plotTitle'), font: { size: 13 } },
      xaxis: Object.assign({ title: { text: I18N.t('s3.xTitle') }, type: axes === 'loglog' ? 'log' : 'linear' }, axes === 'loglog' ? { dtick: 1 } : {}),
      yaxis: axes === 'linlin'
        ? { title: { text: 'G(r)' }, type: 'linear', range: [-0.05, 1.05] }
        : { title: { text: 'G(r)' }, type: 'log', dtick: 1, range: [Math.log10(lo) - 0.5, Math.log10(Math.max(hi, 1)) + 0.15] },
    };
    Plotly.react('plot-corr', traces, layout, { responsive: true, displaylogo: false });
  }

  function loadCorrelations() {
    return fetch('data/correlations.json').then(r => {
      if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
      return r.json();
    }).then(list => {
      CORR = list;
      populateDatasets();
      corrPlot();
    }).catch(e => {
      CORR_ERROR = e;
      $('corr-readout').textContent = 'data/correlations.json: ' + e.message;
    });
  }

  // =============================================================== scene 4: coarse graining
  let coarseBusy = false, coarseLast = 0, coarseLastCfg = '';

  function blockSpin(spins, L, b) {
    const Lb = Math.floor(L / b), out = new Int8Array(Lb * Lb);
    for (let i = 0; i < Lb; i++) for (let j = 0; j < Lb; j++) {
      let sum = 0;
      for (let di = 0; di < b; di++) for (let dj = 0; dj < b; dj++) sum += spins[(i * b + di) * L + j * b + dj];
      out[i * Lb + j] = sum > 0 ? 1 : sum < 0 ? -1 : (Math.random() < 0.5 ? -1 : 1);
    }
    return { L: Lb, spins: out };
  }

  function coarsePanel(title, cap) {
    const d = document.createElement('div'); d.className = 'cell';
    const c = document.createElement('canvas'); c.width = c.height = Math.round(320 * (window.devicePixelRatio || 1));
    d.appendChild(c);
    const tc = document.createElement('div'); tc.className = 'cap'; tc.innerHTML = `<b>${title}</b><br>${cap}`;
    d.appendChild(tc);
    $('coarse-panels').appendChild(d);
    return c;
  }

  function coarseRun() {
    const s = Site.Chain.sim;
    if (!s || coarseBusy) return;
    coarseBusy = true; coarseLast = performance.now();
    try {
      const b = +$('coarse-b').value, levels = +$('coarse-levels').value, L0 = s.L;
      const lv = [{ L: L0, spins: s.spins }];
      for (let k = 1; k <= levels; k++) {
        const prev = lv[lv.length - 1];
        if (Math.floor(prev.L / b) < 2) break;
        lv.push(blockSpin(prev.spins, prev.L, b));
      }
      $('coarse-panels').innerHTML = '';
      const chain = Site.Chain;
      $('coarse-info').textContent = I18N.t('s4.info', {
        origin: I18N.t('s4.origin.live'), L: L0, T: s.T.toFixed(3), Tc: (s.T / TC).toFixed(3),
        alg: I18N.algorithm(s.algorithm), phase: I18N.phase(chain.phase),
        rule: b % 2 ? I18N.t('s4.rule.odd') : I18N.t('s4.rule.ties'), b,
      });
      drawLattice(coarsePanel(I18N.t('s4.original'), `L = ${L0}`), lv[0].spins, L0, null);
      const frac = { '1/2': 2, '1/3': 3, '1/4': 4, '1/8': 8 }[$('crop-size').value];
      const size = Math.floor(L0 / frac), i0 = Math.floor((L0 - size) / 2);
      drawLattice(coarsePanel(I18N.t('s4.zoom'), I18N.t('s4.zoomCap', { size, frac })), lv[0].spins, L0, null, { crop: { i: i0, j: i0, size } });
      for (let k = 1; k < lv.length; k++) {
        drawLattice(coarsePanel(I18N.t('s4.blockTitle', { k }), I18N.t('s4.blockCap', { b, k, L: lv[k].L, scale: Math.pow(b, k) })), lv[k].spins, lv[k].L, null);
      }
      coarseLastCfg = [s.L, s.T, s.algorithm, s.seed].join('|');
    } catch (e) { console.error(e); }
    coarseBusy = false;
  }
  Site.onShow.coarse = () => { coarseLast = 0; coarseRun(); };
  Site.onTick.push(now => {
    if (App.state.scene !== 'coarse' || !$('coarse-auto').checked) return;
    const s = Site.Chain.sim; if (!s) return;
    const cfg = [s.L, s.T, s.algorithm, s.seed].join('|');
    if (cfg !== coarseLastCfg || (Site.Chain.running && now - coarseLast > 2000)) coarseRun();
  });

  // =============================================================== scene 5: conformal maps
  let CONFIGS = null, confSource = { spins: null, L: 0, T: 0, label: '', name: 'current' };
  let confParams = {}, confPending = false, confLastRender = 0, confBuilt = false;
  const orig = $('conf-orig'), mapped = $('conf-mapped');

  function decodeConfig(rec) {
    const raw = atob(rec.spins), N = rec.L * rec.L, out = new Uint8Array(N);
    for (let k = 0; k < N; k++) out[k] = (raw.charCodeAt(k >> 3) >> (7 - (k & 7))) & 1;
    return out;
  }

  function domainText(map) {
    if (map.name === 'mobius') return I18N.t('s5.domain.disc');
    return I18N.t('s5.domain.square', { x0: map.x0.toFixed(2), x1: (map.x0 + 1).toFixed(2), y0: map.y0.toFixed(2), y1: (map.y0 + 1).toFixed(2) });
  }

  function confCurrentMap() {
    const fam = $('conf-map').value;
    return ConformalMaps.make(fam, confParams[fam] || {});
  }

  function buildConfParamControls() {
    const fam = $('conf-map').value, F = ConformalMaps.FAMILIES[fam];
    confParams[fam] = confParams[fam] || Object.assign({}, F.defaults);
    const box = $('conf-params'); box.innerHTML = '';
    for (const c of F.controls) {
      const lab = document.createElement('label');
      lab.innerHTML = `${I18N.t('s5.ctrl.' + c.key)}: <span class="mono" id="conf-val-${c.key}">${confParams[fam][c.key]}</span><input type="range" min="${c.min}" max="${c.max}" step="${c.step}" value="${confParams[fam][c.key]}">`;
      const inp = lab.querySelector('input');
      inp.addEventListener('input', () => {
        confParams[fam][c.key] = +inp.value;
        $('conf-val-' + c.key).textContent = (+inp.value).toFixed(2);
        confSchedule();
      });
      box.appendChild(lab);
    }
    confBuilt = true;
  }

  function drawConfGridOriginal(ctx, map, L, every) {
    const W = orig.width;
    ctx.strokeStyle = 'rgba(214,39,40,0.9)'; ctx.lineWidth = 1;
    for (const line of map.gridLines(L, every, 2)) {
      ctx.beginPath();
      line.forEach((p, k) => { const x = (p[0] - map.x0) * W, y = (map.y0 + 1 - p[1]) * W; k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
      ctx.stroke();
    }
  }

  function confRender() {
    confPending = false;
    if (!confSource.spins) return;
    const map = confCurrentMap(), L = confSource.L;
    $('conf-orig-cap').textContent = confSource.label;
    if (!map.valid()) { $('conf-readout').textContent = I18N.t('s5.invalid'); return; }
    const octx = orig.getContext('2d');
    if (map.name === 'mobius') {
      const off = document.createElement('canvas'); off.width = off.height = orig.width;
      drawLattice(off, confSource.spins, L, null);
      octx.clearRect(0, 0, orig.width, orig.height);
      octx.save(); octx.beginPath(); octx.arc(orig.width / 2, orig.height / 2, orig.width / 2, 0, 2 * Math.PI); octx.clip();
      octx.drawImage(off, 0, 0); octx.restore();
    } else {
      drawLattice(orig, confSource.spins, L, null);
    }
    const t0 = performance.now();
    const res = ConformalMaps.renderMapped(map, confSource.spins, L, mapped.width, mapped.height, { magShade: $('conf-mag').checked, supersample: +$('conf-ss').value || 1 });
    const mctx = mapped.getContext('2d');
    mctx.clearRect(0, 0, mapped.width, mapped.height);
    mctx.putImageData(res.img, 0, 0);
    const every = Math.max(2, +$('conf-grid-every').value || 32);
    if ($('conf-grid').checked) {
      drawConfGridOriginal(octx, map, L, every);
      mctx.strokeStyle = 'rgba(214,39,40,0.9)'; mctx.lineWidth = 1;
      for (const line of map.gridLines(L, every, 150)) {
        mctx.beginPath();
        line.forEach((p, k) => { const w = map.forward(p[0], p[1]); const q = res.toPixel(w[0], w[1]); k ? mctx.lineTo(q[0], q[1]) : mctx.moveTo(q[0], q[1]); });
        mctx.stroke();
      }
    }
    const g = res.geom, cellPx = res.ppu / L, domain = domainText(map);
    $('conf-mapped-cap').textContent = I18N.t('s5.mappedCap', { formula: map.formula, domain });
    $('conf-readout').textContent = I18N.t('s5.readout', {
      formula: map.formula, domain, min: g.magMin.toFixed(3), max: g.magMax.toFixed(3), ratio: (g.magMax / g.magMin).toFixed(2),
      lo: (cellPx * g.magMin).toFixed(2), hi: (cellPx * g.magMax).toFixed(2),
      avg: res.supersample > 1 ? I18N.t('s5.avg', { n: res.supersample }) : I18N.t('s5.undersample'),
      ms: (performance.now() - t0).toFixed(0),
    });
  }

  function confSchedule() {
    if (confPending) return;
    confPending = true;
    requestAnimationFrame(confRender);
  }

  function fitConfCanvases() {
    if (App.state.scene !== 'conformal') return;
    const top = orig.getBoundingClientRect().top + window.scrollY;
    const h = Math.max(240, window.innerHeight - top - 56);
    orig.style.maxHeight = mapped.style.maxHeight = h + 'px';
  }

  function confUseCurrent() {
    const s = Site.Chain.sim; if (!s) return;
    confSource = { spins: Site.bitsFromSpins(s.spins), L: s.L, T: s.T, label: I18N.t('s5.label.live', { L: s.L, T: s.T.toFixed(3), Tc: (s.T / TC).toFixed(3), phase: I18N.phase(Site.Chain.phase) }), name: 'current' };
    confSchedule();
  }

  function confLoadSource() {
    const name = $('conf-source').value;
    if (name === 'current') { confUseCurrent(); return; }
    if (!CONFIGS) return;
    const rec = CONFIGS.find(c => c.name === name);
    if (!rec) return;
    confSource = { spins: decodeConfig(rec), L: rec.L, T: rec.T,
      label: I18N.t('s5.label.saved', { name, L: rec.L, T: rec.T.toFixed(3), Tc: rec.T_over_Tc.toFixed(3) }), name };
    confSchedule();
  }

  function downloadCanvas(canvas, filename) {
    canvas.toBlob(blob => {
      if (!blob) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    });
    $('conf-files').textContent = filename;
  }

  function confFileName(kind) {
    const map = confCurrentMap();
    const tag = (confSource.name || 'config').replace(/[^\w.-]+/g, '_');
    return `ising_${tag}_${map.name}_${kind}.png`;
  }

  Site.onShow.conformal = () => {
    if (!confBuilt) buildConfParamControls();
    if (!confSource.spins) {
      if (CONFIGS) confLoadSource(); else confUseCurrent();
    }
    confSchedule();
    requestAnimationFrame(fitConfCanvases);
  };
  Site.onTick.push(now => {
    if (App.state.scene !== 'conformal') return;
    if ($('conf-source').value === 'current' && Site.Chain.sim && now - confLastRender > 250) {
      confLastRender = now;
      confUseCurrent();
    }
  });

  function loadConfigs() {
    return fetch('data/configs.json').then(r => {
      if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
      return r.json();
    }).then(list => {
      CONFIGS = list;
      const sel = $('conf-source');
      sel.innerHTML = `<option value="current">${Site.esc(I18N.t('s5.current'))}</option>` +
        list.map(c => `<option value="${Site.esc(c.name)}">${Site.esc(c.name)}</option>`).join('');
      const preferred = list.find(c => c.name === 'L1024_T1.000Tc_seed1');
      sel.value = preferred ? preferred.name : 'current';
      if (App.state.scene === 'conformal') confLoadSource();
    }).catch(e => { $('conf-readout').textContent = 'data/configs.json: ' + e.message; });
  }

  // =============================================================== bind and boot
  document.addEventListener('DOMContentLoaded', () => {
    // scene 3
    ['corr-dataset', 'corr-axes', 'corr-show-fit', 'corr-ref-power', 'corr-ref-exp'].forEach(id => $(id).addEventListener('change', corrPlot));
    Site.onShow.corr = () => { if (CORR) corrPlot(); };
    loadCorrelations();

    // scene 4
    $('coarse-run').addEventListener('click', coarseRun);
    ['coarse-b', 'coarse-levels', 'crop-size'].forEach(id => $(id).addEventListener('change', coarseRun));

    // scene 5
    if (!confBuilt) buildConfParamControls();
    $('conf-map').addEventListener('change', () => { buildConfParamControls(); confSchedule(); requestAnimationFrame(fitConfCanvases); });
    ['conf-grid', 'conf-grid-every', 'conf-mag', 'conf-ss'].forEach(id => $(id).addEventListener('change', confSchedule));
    $('conf-source').addEventListener('change', confLoadSource);
    $('conf-export').addEventListener('click', () => downloadCanvas(mapped, confFileName('mapped')));
    $('conf-export-orig').addEventListener('click', () => downloadCanvas(orig, confFileName('original')));
    window.addEventListener('resize', fitConfCanvases);
    loadConfigs();
  });
})();
