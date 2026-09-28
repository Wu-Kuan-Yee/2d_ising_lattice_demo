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
      out.push({ x: r, y: r.map(x => A * Math.pow(x, -0.25)), name: 'reference r^(−1/4) (critical, L = ∞), normalised at r_min', mode: 'lines', line: { color: '#888', dash: 'dot', width: 1.5 } });
    }
    if ($('corr-ref-exp').checked && Math.abs(T / TC - 1) > 0.0005) {
      const xi = xiExact(T), p = T > TC ? 0.5 : 2;          // exact asymptotics: r^(−1/2) e^(−r/ξ) above Tc, r^(−2) e^(−r/ξ) below
      const A = c.G[k0] / (Math.exp(-c.r[k0] / xi) * Math.pow(c.r[k0], -p));
      out.push({ x: r, y: r.map(x => A * Math.exp(-x / xi) * Math.pow(x, -p)), name: `reference r^(−${p}) exp(−r/ξ), exact ξ(T) = ${xi.toFixed(2)} (L = ∞${T < TC ? ', ordered phase' : ''}), normalised at r_min`, mode: 'lines', line: { color: '#888', dash: 'dash', width: 1.5 } });
    }
    return out;
  }

  function plot() {
    if (App.state.scene !== 'corr') return;
    const s = App.state.status; if (!s) return;
    const traces = [];
    const axes = $('corr-axes').value;
    let text = '';
    const add = (c, label, color, T, L) => {
      const keep = c.r.map((r, k) => k).filter(k => c.r[k] > 0);
      traces.push({ x: keep.map(k => c.r[k]), y: keep.map(k => c.G[k]), error_y: { type: 'data', array: keep.map(k => c.err[k]), visible: true, thickness: 1 },
        name: label, mode: 'markers', marker: { color, size: 6 } });
      const fc = fitCurve(c.fit, c.fit_kind, c.r);
      if (fc) traces.push({ x: fc.x, y: fc.y, name: `fit ${c.fit_kind === 'power' ? 'A r^(−η)' : (c.fit.prefactor ? `A r^(−${c.fit.prefactor}) e^(−r/ξ)` : 'A e^(−r/ξ)')} on [${c.fit.rmin}, ${c.fit.rmax}] (${label.split(' ')[0]})`, mode: 'lines', line: { color, width: 2.5 } });
      traces.push(...refTraces(c, T, L, color));
    };
    if (live) {
      add(live, `live: L = ${s.L}, T = ${(s.T / TC).toFixed(3)} Tc, ${live.n_samples} samples`, '#23509c', s.T, s.L);
      const f = live.fit;
      const nearTc = Math.abs(s.T / TC - 1) < 0.05;
      text += `LIVE  (${s.algorithm}, ${s.periodic ? 'periodic' : 'free'}, seed ${s.seed})\n` +
        `samples ${live.n_samples}, block size ${live.block_size} (τ_int[m²] ≈ ${App.fmt(live.tau_int_m2, 1)}), ${live.n_blocks} blocks → jackknife errors\n` +
        `subtracted constant ${live.subtract === 'none' ? 'none' : live.subtract === 'mean' ? '⟨m⟩²' : '⟨|m|⟩²'} = ${live.const == null ? '–' : live.const.toExponential(3)}   (⟨m⟩ = ${App.fmt(live.m_mean, 4)}, ⟨|m|⟩ = ${App.fmt(live.mabs_mean, 4)})\n` +
        (f ? (live.fit_kind === 'power' ? `power-law fit r ∈ [${f.rmin}, ${f.rmax}]: η = ${App.fmt(f.eta, 4)} ± ${App.fmt(f.eta_err, 4)}   (theory 1/4 = 2Δσ)\n`
          : `exponential fit r ∈ [${f.rmin}, ${f.rmax}]${f.prefactor ? ` with r^(−${f.prefactor})` : ''}: ξ = ${App.fmt(f.xi, 3)} ± ${App.fmt(f.xi_err, 3)}   (exact L = ∞: ${s.T > TC ? xiExact(s.T).toFixed(3) : (s.T < TC ? xiExact(s.T).toFixed(3) + ' [ordered phase; asymptotic form r^(−2) e^(−r/ξ)]' : '∞')})\n`) : 'fit: not enough points\n') +
        (s.algorithm === 'metropolis' && nearTc ? `note: with Metropolis near Tc the true autocorrelation time is ~L^2.2 sweeps (≈ ${Math.round(Math.pow(s.L, 2.17)).toExponential(1)} here); a short run underestimates τ_int and the errors — use Wolff for statistics\n` : '');
    } else {
      text += 'LIVE: no samples yet — press "Start sampling" in the Simulation panel (G(r) accumulates only in the sampling phase).\n';
    }
    if (pre) {
      const m = pre.meta;
      add(pre, `precomputed: L = ${m.L}, T = ${m.T_over_Tc.toFixed(3)} Tc, ${m.n_chains}×${m.n_samples_per_chain} samples`, '#b5321f', m.T, m.L);
      const f = pre.fit;
      text += `\nPRECOMPUTED ${pre.name}  (${m.n_chains} independent chains × ${m.n_samples_per_chain} samples, errors over chains, generated by ${m.source})\n` +
        `⟨e⟩ = ${m.e_mean.toFixed(5)} ± ${m.e_err.toFixed(5)} (exact L=∞: ${m.e_exact_infinite.toFixed(5)}); subtract ${pre.subtract}\n` +
        (f ? (pre.fit_kind === 'power' ? `power-law fit r ∈ [${f.rmin}, ${f.rmax}]: η = ${App.fmt(f.eta, 4)} ± ${App.fmt(f.eta_err, 4)}\n`
          : `exponential fit r ∈ [${f.rmin}, ${f.rmax}]${f.prefactor ? ` with r^(−${f.prefactor})` : ''}: ξ = ${App.fmt(f.xi, 3)} ± ${App.fmt(f.xi_err, 3)}   (exact L = ∞: ${m.xi_exact_infinite === null ? '∞' : (+m.xi_exact_infinite).toFixed(3)})\n`) : '');
    }
    $('corr-readout').textContent = text;
    // y range: ignore points that are consistent with zero (they only add noise on a log axis)
    let ylo = 1, yhi = 1e-9;
    for (const c of [live, pre]) if (c) for (let k = 0; k < c.r.length; k++) { const g = c.G[k], e = c.err[k] || 0; if (g > 0 && g > 2 * e) { if (g < ylo) ylo = g; if (g > yhi) yhi = g; } }
    ylo = Math.max(ylo, 1e-7);
    const logRange = [Math.log10(ylo) - 0.5, Math.log10(Math.max(yhi, 1)) + 0.15];
    const layout = { margin: { l: 60, r: 20, t: 30, b: 60 }, font: { size: 12 }, paper_bgcolor: 'white', plot_bgcolor: 'white',
      legend: { orientation: 'h', x: 0, y: -0.14, xanchor: 'left', yanchor: 'top', font: { size: 11 } },
      title: { text: 'connected two-point function G(r) along lattice axes', font: { size: 13 } },
      xaxis: { title: { text: 'r (lattice spacings)' }, type: axes === 'loglog' ? 'log' : 'linear' },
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
      sel.innerHTML = '<option value="">overlay precomputed dataset…</option>' +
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
