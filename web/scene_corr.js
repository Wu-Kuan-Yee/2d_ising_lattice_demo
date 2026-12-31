// Scene 3: connected two-point function G(r) accumulated from live samples, fits, references, precomputed overlays.
(function () {
  const $ = id => document.getElementById(id);
  let live = null, pre = null, lastPlot = 0;

  function xiExact(T) {            // exact Onsager correlation length (same formulas as ising/exact.py)
    const K = 1 / T, Ks = -0.5 * Math.log(Math.tanh(K));
    const inv = T > TC ? 2 * (Ks - K) : 4 * (K - Ks);
    return inv > 0 ? 1 / inv : Infinity;
  }

  function sendOptions() {
    App.send({ cmd: 'options', accumulate_corr: $('corr-accumulate').checked, corr_subtract: $('corr-subtract').value,
      fit_kind: $('corr-fitkind').value, fit_rmin: +$('corr-rmin').value || null, fit_rmax: +$('corr-rmax').value || null, fit_oz: $('corr-oz').checked });
    if (pre) loadPre(pre.name);
  }

  function fitCurve(fit, kind, r) {
    if (!fit) return null;
    const x = [], y = [];
    for (const rr of r) if (rr >= fit.rmin && rr <= fit.rmax && rr > 0) {
      x.push(rr);
      y.push(kind === 'power' ? fit.A * Math.pow(rr, -fit.eta) : fit.A * Math.exp(-rr / fit.xi) * Math.pow(rr, -(fit.prefactor || 0)));
    }
    return { x, y };
  }

  function refTraces(c, T, L, color) {
    const out = [];
    const rmin = (c.fit && c.fit.rmin) || +$('corr-rmin').value || 2;
    const k0 = c.r.findIndex(r => r >= rmin && r > 0);
    if (k0 < 0 || !(c.G[k0] > 0)) return out;
    const r = c.r.filter(r => r >= rmin && r <= L / 2);
    if ($('corr-ref-power').checked) {
      const A = c.G[k0] * Math.pow(c.r[k0], 0.25);
      out.push({ x: r, y: r.map(x => A * Math.pow(x, -0.25)), name: I18N.t('s3.refPowerName'), mode: 'lines', line: { color: '#888', dash: 'dot', width: 1.5 } });
    }
    if ($('corr-ref-exp').checked && Math.abs(T / TC - 1) > 0.0005) {
      const xi = xiExact(T), p = T > TC ? 0.5 : 2;          // exact asymptotics: r^(−1/2) e^(−r/ξ) above Tc, r^(−2) e^(−r/ξ) below
      const A = c.G[k0] / (Math.exp(-c.r[k0] / xi) * Math.pow(c.r[k0], -p));
      out.push({ x: r, y: r.map(x => A * Math.exp(-x / xi) * Math.pow(x, -p)), name: I18N.t('s3.refExpName', { p, xi: xi.toFixed(2), phase: T < TC ? I18N.t('s3.ordered') : '' }), mode: 'lines', line: { color: '#888', dash: 'dash', width: 1.5 } });
    }
    return out;
  }

  function plot() {
    if (App.state.scene !== 'corr') return;
    const s = App.state.status; if (!s) return;
    const traces = [];
    const axes = $('corr-axes').value;
    let text = '';
    const add = (c, label, color, T, L, kind) => {
      const keep = c.r.map((r, k) => k).filter(k => c.r[k] > 0);
      traces.push({ x: keep.map(k => c.r[k]), y: keep.map(k => c.G[k]), error_y: { type: 'data', array: keep.map(k => c.err[k]), visible: true, thickness: 1 },
        name: label, mode: 'markers', marker: { color, size: 6 } });
      const fc = fitCurve(c.fit, c.fit_kind, c.r);
      const formula = c.fit_kind === 'power' ? 'A r^(−η)' : (c.fit.prefactor ? `A r^(−${c.fit.prefactor}) e^(−r/ξ)` : 'A e^(−r/ξ)');
      if (fc) traces.push({ x: fc.x, y: fc.y, name: I18N.t('s3.fitName', { formula, rmin: c.fit.rmin, rmax: c.fit.rmax, which: I18N.t(kind === 'live' ? 's3.kind.live' : 's3.kind.pre') }), mode: 'lines', line: { color, width: 2.5 } });
      traces.push(...refTraces(c, T, L, color));
    };
    if (live) {
      add(live, I18N.t('s3.liveName', { L: s.L, T: (s.T / TC).toFixed(3), n: live.n_samples }), '#23509c', s.T, s.L, 'live');
      const f = live.fit;
      const nearTc = Math.abs(s.T / TC - 1) < 0.05;
      const bc = s.periodic ? I18N.t('st.periodic') : I18N.t('st.free');
      text += I18N.t('s3.r.liveHeader', { alg: I18N.algorithm(s.algorithm), bc, seed: s.seed }) + '\n' +
        I18N.t('s3.r.samples', { n: live.n_samples, b: live.block_size, tau: App.fmt(live.tau_int_m2, 1), nb: live.n_blocks }) + '\n' +
        I18N.t('s3.r.subtract', { c: I18N.subtract(live.subtract), val: live.const == null ? '–' : live.const.toExponential(3), m: App.fmt(live.m_mean, 4), mabs: App.fmt(live.mabs_mean, 4) }) + '\n' +
        (f ? (live.fit_kind === 'power'
          ? I18N.t('s3.r.powerFit', { rmin: f.rmin, rmax: f.rmax, eta: App.fmt(f.eta, 4), err: App.fmt(f.eta_err, 4) }) + '\n'
          : I18N.t('s3.r.expFit', { rmin: f.rmin, rmax: f.rmax, prefactor: f.prefactor ? I18N.t('s3.r.prefactor', { p: f.prefactor }) : '', xi: App.fmt(f.xi, 3), err: App.fmt(f.xi_err, 3),
              exact: s.T > TC ? xiExact(s.T).toFixed(3) : (s.T < TC ? xiExact(s.T).toFixed(3) + I18N.t('s3.r.ordered') : '∞') }) + '\n')
          : I18N.t('s3.r.noFit') + '\n') +
        (s.algorithm === 'metropolis' && nearTc ? I18N.t('s3.r.metroNote', { x: Math.round(Math.pow(s.L, 2.17)).toExponential(1) }) : '');
    } else {
      text += I18N.t('s3.r.noSamples');
    }
    if (pre) {
      const m = pre.meta;
      add(pre, I18N.t('s3.preName', { L: m.L, T: m.T_over_Tc.toFixed(3), n: `${m.n_chains}×${m.n_samples_per_chain}` }), '#b5321f', m.T, m.L, 'pre');
      const f = pre.fit;
      text += '\n' + I18N.t('s3.r.preHeader', { name: pre.name, nc: m.n_chains, ns: m.n_samples_per_chain, src: m.source }) + '\n' +
        I18N.t('s3.r.preEnergy', { e: m.e_mean.toFixed(5), err: m.e_err.toFixed(5), exact: m.e_exact_infinite.toFixed(5), sub: I18N.subtract(pre.subtract) }) + '\n' +
        (f ? (pre.fit_kind === 'power'
          ? I18N.t('s3.r.powerFit', { rmin: f.rmin, rmax: f.rmax, eta: App.fmt(f.eta, 4), err: App.fmt(f.eta_err, 4) }) + '\n'
          : I18N.t('s3.r.expFit', { rmin: f.rmin, rmax: f.rmax, prefactor: f.prefactor ? I18N.t('s3.r.prefactor', { p: f.prefactor }) : '', xi: App.fmt(f.xi, 3), err: App.fmt(f.xi_err, 3),
              exact: m.xi_exact_infinite === null ? '∞' : (+m.xi_exact_infinite).toFixed(3) }) + '\n') : '');
    }
    $('corr-readout').textContent = text;
    // y range: ignore points that are consistent with zero (they only add noise on a log axis)
    let ylo = 1, yhi = 1e-9;
    for (const c of [live, pre]) if (c) for (let k = 0; k < c.r.length; k++) { const g = c.G[k], e = c.err[k] || 0; if (g > 0 && g > 2 * e) { if (g < ylo) ylo = g; if (g > yhi) yhi = g; } }
    ylo = Math.max(ylo, 1e-7);
    const logRange = [Math.log10(ylo) - 0.5, Math.log10(Math.max(yhi, 1)) + 0.15];
    const layout = { margin: { l: 60, r: 20, t: 30, b: 60 }, font: { size: 12 }, paper_bgcolor: 'white', plot_bgcolor: 'white',
      legend: { orientation: 'h', x: 0, y: -0.14, xanchor: 'left', yanchor: 'top', font: { size: 11 } },
      title: { text: I18N.t('s3.plotTitle'), font: { size: 13 } },
      xaxis: { title: { text: I18N.t('s3.xTitle') }, type: axes === 'loglog' ? 'log' : 'linear' },
      yaxis: axes === 'linlin' ? { title: { text: 'G(r)' }, type: 'linear', range: [-0.05, 1.05] } : { title: { text: 'G(r)' }, type: 'log', range: logRange } };
    Plotly.react('plot-corr', traces, layout, { responsive: true, displaylogo: false });
  }

  async function loadPre(name) {
    if (!name) { pre = null; plot(); return; }
    try {
      pre = await App.api('/api/correlation/precomputed', { name, kind: $('corr-fitkind').value, rmin: +$('corr-rmin').value || null, rmax: +$('corr-rmax').value || null, oz: $('corr-oz').checked, subtract: $('corr-subtract').value });
      plot();
    } catch (e) { App.error(e); }
  }

  async function refreshPreList() {
    try {
      const list = await App.api('/api/correlation/precomputed');
      const sel = $('corr-precomputed');
      sel.innerHTML = `<option value="">${App.esc(I18N.t('s3.overlay'))}</option>` +
        list.map(c => `<option value="${App.esc(c.name)}">${App.esc(c.name)} (${App.esc(c.meta.n_chains)}×${App.esc(c.meta.n_samples_per_chain)})</option>`).join('');
    } catch (e) { App.error(e); }
  }

  App.on('ready', () => {
    ['corr-axes', 'corr-ref-power', 'corr-ref-exp'].forEach(id => $(id).addEventListener('change', plot));
    ['corr-subtract', 'corr-fitkind', 'corr-rmin', 'corr-rmax', 'corr-oz', 'corr-accumulate'].forEach(id => $(id).addEventListener('change', sendOptions));
    $('corr-clear').addEventListener('click', () => { App.send({ cmd: 'clear_stats' }); live = null; plot(); });
    $('corr-precomputed').addEventListener('change', () => loadPre($('corr-precomputed').value));
    $('corr-precomputed-clear').addEventListener('click', () => { $('corr-precomputed').value = ''; loadPre(''); });
    refreshPreList();
    App.on('status', s => {
      if (s.corr) live = s.corr;
      else if (s.stats && s.stats.n === 0) live = null;
      const now = performance.now(); if (now - lastPlot > 600) { lastPlot = now; plot(); }
    });
    App.on('frame', f => { if (App.state.scene === 'corr') App.drawLattice($('corr-canvas'), f.spins, f.L, null); });
    App.on('scene', n => { if (n === 'corr') { sendOptions(); refreshPreList(); if (App.state.frame) App.drawLattice($('corr-canvas'), App.state.frame.spins, App.state.frame.L, null); plot(); } });
  });
})();
