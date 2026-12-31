// Static demo page: in-browser Markov chain (scenes 2-5), small-lattice demo (scene 1)
// and the shared scene switching / status plumbing.  Scenes 3-5 live in scenes.js.
(function () {
  const { TC, IsingSim, SamplerStats, exactEnergy, exactMagnetization } = window.IsingLab;
  const $ = id => document.getElementById(id);
  const Site = { TC, $, onShow: {}, onTick: [] };
  window.Site = Site;
  window.App = { state: { scene: 'lattice' } };   // read by static/i18n.js before a language-switch reload

  const fmt = (x, d) => (x === null || x === undefined || Number.isNaN(x)) ? '–' : (+x).toFixed(d === undefined ? 4 : d);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  Site.fmt = fmt; Site.esc = esc;

  // ------------------------------------------------------------------ lattice drawing
  function drawLattice(canvas, spins, L, mask, opts) {
    opts = opts || {};
    if (!spins) return;
    let off = canvas._off;
    if (!off || off.width !== L) {
      off = document.createElement('canvas'); off.width = off.height = L; canvas._off = off;
    }
    const octx = off.getContext('2d');
    const img = octx.createImageData(L, L), d = img.data;
    for (let k = 0; k < L * L; k++) {
      const o = 4 * k, up = spins[k] > 0;
      if (mask && mask[k]) { if (up) { d[o] = 255; d[o + 1] = 120; d[o + 2] = 60; } else { d[o] = 170; d[o + 1] = 30; d[o + 2] = 10; } }
      else { d[o] = d[o + 1] = d[o + 2] = up ? 255 : 0; }
      d[o + 3] = 255;
    }
    octx.putImageData(img, 0, 0);
    const rect = canvas.getBoundingClientRect();
    if (rect.width > 0) {
      const px = Math.round(rect.width * (window.devicePixelRatio || 1));
      if (canvas.width !== px || canvas.height !== px) { canvas.width = canvas.height = px; }
    }
    const ctx = canvas.getContext('2d');
    const srcSize = opts.crop ? opts.crop.size : L;
    ctx.imageSmoothingEnabled = srcSize > canvas.width;
    ctx.imageSmoothingQuality = 'high';
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (opts.crop) { const c = opts.crop; ctx.drawImage(off, c.j, c.i, c.size, c.size, 0, 0, canvas.width, canvas.height); }
    else ctx.drawImage(off, 0, 0, canvas.width, canvas.height);
  }
  Site.drawLattice = drawLattice;
  Site.bitsFromSpins = function (spins) {
    const out = new Uint8Array(spins.length);
    for (let k = 0; k < spins.length; k++) out[k] = spins[k] > 0 ? 1 : 0;
    return out;
  };

  // ------------------------------------------------------------------ live Markov chain
  const Chain = {
    sim: null, running: true, phase: 'equilibrating',
    stats: new SamplerStats(), series: { t: [], e: [], m: [] },
    sampleUnits: 1, highlight: false, lastMask: null, lastClusterFrac: null,
    rate: 0, e: 0, m: 0, source: 'fresh',

    configure(opts) {
      this.sim = new IsingSim(opts);
      this.phase = 'equilibrating';
      this.stats.reset();
      this.series = { t: [], e: [], m: [] };
      this.lastMask = null; this.lastClusterFrac = null; this.sampleUnits = 1;
      this.source = 'fresh';
      this.record();
      this.syncControls();
    },
    syncControls() {
      const s = this.sim; if (!s) return;
      $('T-slider').value = s.T; $('T-input').value = s.T.toFixed(3);
      $('T-label').innerHTML = `T = ${s.T.toFixed(3)} = ${(s.T / TC).toFixed(3)} T<sub>c</sub>`;
      $('L-select').value = String(s.L); $('seed-input').value = s.seed;
      $('init-select').value = s.init; $('alg-select').value = s.algorithm;
      $('bc-select').value = s.periodic ? 'periodic' : 'free';
    },
    beginEquilibration() {
      this.phase = 'equilibrating';
      this.stats.reset();
      this.series = { t: [], e: [], m: [] };
      this.lastMask = null;
      this.record();
    },
    startSampling() {
      this.sampleUnits = this.sim.unitsPerSweep();
      this.stats.reset();
      this.phase = 'sampling';
    },
    requilibrate() {
      this.phase = 'equilibrating';
      this.stats.reset();
      this.lastMask = null;
    },
    setT(T) {
      if (!(T > 0) || !Number.isFinite(T)) return;
      this.sim.setTemperature(T);
      this.beginEquilibration();
      $('T-slider').value = T; $('T-input').value = T.toFixed(3);
      $('T-label').innerHTML = `T = ${T.toFixed(3)} = ${(T / TC).toFixed(3)} T<sub>c</sub>`;
    },
    setAlgorithm(a) {
      if (!this.sim || a === this.sim.algorithm) return;
      this.sim.setAlgorithm(a);
      this.series = { t: [], e: [], m: [] };
      this.lastMask = null;
      if (this.phase === 'sampling') this.startSampling();
      else { this.phase = 'equilibrating'; this.stats.reset(); }
    },
    record() {
      const s = this.sim; if (!s) return;
      this.e = s.energyPerSite(); this.m = s.magnetization();
      const t = s.mcTime()[0];
      this.series.t.push(t); this.series.e.push(this.e); this.series.m.push(this.m);
      if (this.series.t.length > 4000) {
        for (const k in this.series) this.series[k].splice(0, this.series[k].length - 4000);
      }
      if (this.phase === 'sampling') this.stats.add(this.e, this.m);
    },
    tick(budgetMs) {
      const t0 = performance.now(), s = this.sim;
      if (!s) return 0;
      const hl = this.highlight && s.algorithm === 'wolff';
      let units = 0;
      if (this.phase === 'sampling') {
        while (performance.now() - t0 < budgetMs) {
          const n = this.sampleUnits;
          for (let k = 0; k < n; k++) {
            if (s.algorithm === 'metropolis') s.metropolisSweep();
            else {
              const r = s.wolffStep(hl && k === n - 1);
              if (hl && k === n - 1) { this.lastMask = r.mask; this.lastClusterFrac = r.frac; }
            }
          }
          units += n;
          this.record();
        }
      } else {
        while (performance.now() - t0 < budgetMs) {
          const slice = performance.now();
          while (performance.now() - slice < 4) {
            if (s.algorithm === 'metropolis') { s.metropolisSweep(); units++; }
            else { s.wolffStep(false); units++; }
          }
          if (hl) {
            const r = s.wolffStep(true); units++;
            this.lastMask = r.mask; this.lastClusterFrac = r.frac;
          }
          this.record();
        }
      }
      const dt = Math.max(1, performance.now() - t0);
      this.rate = units / (dt / 1000);
      return units;
    },
    step() {
      const s = this.sim; if (!s) return;
      const hl = this.highlight && s.algorithm === 'wolff';
      if (s.algorithm === 'metropolis') { s.metropolisSweep(); this.lastMask = null; }
      else { const r = s.wolffStep(hl); this.lastMask = r.mask; this.lastClusterFrac = r.frac; }
      this.record();
    },
  };
  Site.Chain = Chain;

  // ------------------------------------------------------------------ exact reference curves
  const exactT = [];
  for (let T = 0.8; T <= 4.0001; T += 0.02) exactT.push(+T.toFixed(4));
  const EXACT = { T: exactT, e: exactT.map(exactEnergy), m: exactT.map(exactMagnetization) };

  // ------------------------------------------------------------------ scene 1: small lattice
  const Demo = {
    sim: null, last: null, attempts: 0, accepted: 0,

    reset() {
      const L = Math.min(64, Math.max(3, Math.floor(+$('demo-L').value || 12)));
      $('demo-L').value = L;
      const T = +$('demo-T').value, seed = +$('demo-seed').value || 0;
      const init = $('demo-init').value, periodic = $('demo-bc').value === 'periodic';
      this.sim = new IsingSim({ L, T, algorithm: 'metropolis', init, periodic, seed });
      this.last = null; this.attempts = 0; this.accepted = 0;
      this.draw(); this.describe();
    },
    attempt(i, j) {
      const r = this.sim.singleStep(i, j);
      this.attempts++; if (r.accepted) this.accepted++;
      this.last = r;
      this.draw(); this.describe();
    },
    randomAttempts(n) {
      const s = this.sim;
      for (let k = 0; k < n; k++) {
        const i = (s.rng() * s.L) | 0, j = (s.rng() * s.L) | 0;
        const r = s.singleStep(i, j);
        this.attempts++; if (r.accepted) this.accepted++;
        this.last = r;
      }
      this.draw(); this.describe();
    },
    draw() {
      const canvas = $('demo-canvas'), s = this.sim; if (!s) return;
      const L = s.L, ctx = canvas.getContext('2d'), W = canvas.width, cell = W / L;
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, W, W);
      for (let i = 0; i < L; i++) for (let j = 0; j < L; j++) {
        ctx.fillStyle = s.spins[i * L + j] > 0 ? '#ffffff' : '#111111';
        ctx.fillRect(j * cell, i * cell, cell, cell);
      }
      ctx.strokeStyle = '#bbb'; ctx.lineWidth = 1;
      for (let k = 0; k <= L; k++) {
        ctx.beginPath(); ctx.moveTo(k * cell, 0); ctx.lineTo(k * cell, W); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, k * cell); ctx.lineTo(W, k * cell); ctx.stroke();
      }
      if (cell >= 18) {
        for (let i = 0; i < L; i++) for (let j = 0; j < L; j++) {
          const up = s.spins[i * L + j] > 0;
          ctx.strokeStyle = up ? '#555' : '#ccc'; ctx.lineWidth = Math.max(1, cell / 14);
          const cx = j * cell + cell / 2, cy = i * cell + cell / 2, h = cell * 0.3;
          ctx.beginPath(); ctx.moveTo(cx, cy + (up ? h : -h)); ctx.lineTo(cx, cy - (up ? h : -h)); ctx.stroke();
          ctx.beginPath(); const tip = cy - (up ? h : -h), d = up ? 1 : -1;
          ctx.moveTo(cx - h * 0.45, tip + d * h * 0.45); ctx.lineTo(cx, tip); ctx.lineTo(cx + h * 0.45, tip + d * h * 0.45); ctx.stroke();
        }
      }
      const last = this.last;
      if (last) {
        ctx.lineWidth = Math.max(2, cell / 8);
        for (const [a, b] of last.neighbours) { ctx.strokeStyle = '#3a7bd5'; ctx.strokeRect(b * cell + 2, a * cell + 2, cell - 4, cell - 4); }
        ctx.strokeStyle = last.accepted ? '#2a9d3a' : '#d62728';
        ctx.strokeRect(last.j * cell + 2, last.i * cell + 2, cell - 4, cell - 4);
      }
    },
    describe() {
      const s = this.sim, l = this.last; if (!s) return;
      $('demo-T-label').innerHTML = `T = ${s.T.toFixed(3)} = ${(s.T / TC).toFixed(3)} T<sub>c</sub>`;
      $('demo-stats').textContent = I18N.t('s1.stats.L', { L: s.L, bc: s.periodic ? I18N.t('st.periodic') : I18N.t('st.free'), N: s.N }) + '\n' +
        `E = ${s.energy()}   e = E/N = ${s.energyPerSite().toFixed(4)}\nm = ${s.magnetization().toFixed(4)}\n` +
        I18N.t('s1.stats.attempts', { a: this.attempts, acc: this.accepted }) + (this.attempts ? ` (${(100 * this.accepted / this.attempts).toFixed(1)}%)` : '');
      if (!l) { $('demo-detail').textContent = I18N.t('s1.noDetail'); return; }
      const pTxt = l.dE <= 0 ? I18N.t('s1.pAlways') : `exp(−${l.dE}/${s.T.toFixed(3)}) = ${l.p.toFixed(4)}`;
      $('demo-detail').textContent = I18N.t('s1.detail', { i: l.i, j: l.j, s: l.s > 0 ? '+1' : '−1', h: l.h, k: l.neighbours.length, dE: l.dE, p: pTxt }) + '\n' +
        (l.dE > 0
          ? I18N.t('s1.randomU', { u: l.u.toFixed(4), outcome: l.accepted ? I18N.t('s1.flip') : I18N.t('s1.keep') })
          : I18N.t('s1.alwaysFlip'));
    },
    updateT(T) {
      const s = this.sim; if (!s) return;
      s.setTemperature(T);
      $('demo-T').value = T;
      $('demo-T-label').innerHTML = `T = ${T.toFixed(3)} = ${(T / TC).toFixed(3)} T<sub>c</sub>`;
    },
    bind() {
      $('demo-reset').addEventListener('click', () => this.reset());
      $('demo-step').addEventListener('click', () => {
        const s = this.sim; this.attempt((s.rng() * s.L) | 0, (s.rng() * s.L) | 0);
      });
      $('demo-run10').addEventListener('click', () => this.randomAttempts(10));
      $('demo-run100').addEventListener('click', () => this.randomAttempts(100));
      $('demo-sweep').addEventListener('click', () => this.randomAttempts(this.sim.L * this.sim.L));
      $('demo-sweep100').addEventListener('click', () => this.randomAttempts(100 * this.sim.L * this.sim.L));
      $('demo-T').addEventListener('input', () => this.updateT(+$('demo-T').value));
      document.querySelectorAll('#scene-lattice button[data-dt]').forEach(b => b.addEventListener('click', () => {
        this.updateT(b.dataset.dt === 'tc' ? TC : +b.dataset.dt);
      }));
      $('demo-canvas').addEventListener('click', ev => {
        const s = this.sim; if (!s) return;
        const r = $('demo-canvas').getBoundingClientRect(), cell = r.width / s.L;
        const j = Math.floor((ev.clientX - r.left) / cell), i = Math.floor((ev.clientY - r.top) / cell);
        if (i >= 0 && i < s.L && j >= 0 && j < s.L) this.attempt(i, j);
      });
    },
  };
  Site.Demo = Demo;

  // ------------------------------------------------------------------ status bar and scene 2
  let lastStatus = 0, lastFrame = 0, lastCharts = 0;

  function updateStatus() {
    const s = Chain.sim; if (!s) return;
    const [t, unit] = s.mcTime();
    const ph = $('st-phase');
    ph.textContent = (Chain.running ? '▶ ' : '❚❚ ') + (Chain.phase === 'sampling' ? I18N.t('st.sampling') : I18N.t('st.equilibrating'));
    ph.className = 'chip ' + (Chain.phase === 'sampling' ? 'ok' : 'warn');
    $('st-T').textContent = `T = ${s.T.toFixed(3)} = ${(s.T / TC).toFixed(3)} Tc`;
    $('st-L').textContent = I18N.t('st.L', { L: s.L, bc: s.periodic ? I18N.t('st.periodic') : I18N.t('st.free'), seed: s.seed });
    $('st-alg').textContent = I18N.algorithm(s.algorithm);
    $('st-time').textContent = unit === 'sweeps'
      ? I18N.t('st.sweeps', { n: t.toFixed(0) })
      : I18N.t('st.clusterFlips', { n: t, eq: s.equivalentSweeps().toFixed(1) });
    $('st-obs').textContent = `e = ${fmt(Chain.e, 4)}, m = ${fmt(Chain.m, 4)}`;
    let rate = Chain.running ? `${Chain.rate.toFixed(0)} ${I18N.unit(unit)}/s` : I18N.t('st.paused');
    if (Chain.phase === 'sampling' && Chain.sampleUnits) rate += I18N.t('st.measuring', { n: Chain.sampleUnits, unit: I18N.unit(unit) });
    if (s.algorithm === 'wolff' && Chain.lastClusterFrac != null) rate += I18N.t('st.clusterFrac', { p: (100 * Chain.lastClusterFrac).toFixed(1) });
    if (s.algorithm === 'metropolis' && s.sweeps > 0) rate += I18N.t('st.acceptance', { p: (100 * s.accepted / (s.sweeps * s.N)).toFixed(1) });
    $('st-rate').textContent = rate;
  }

  const layoutBase = { margin: { l: 55, r: 50, t: 30, b: 60 }, font: { size: 12 }, paper_bgcolor: 'white', plot_bgcolor: 'white',
    showlegend: true, legend: { orientation: 'h', y: -0.28, font: { size: 10.5 } } };

  function drawPhaseFrame() {
    const s = Chain.sim; if (!s) return;
    drawLattice($('main-canvas'), s.spins, s.L, Chain.lastMask);
    const [t] = s.mcTime();
    $('main-caption').textContent = I18N.t('s2.cap', {
      L: s.L, T: s.T.toFixed(3), Tc: (s.T / TC).toFixed(3), phase: I18N.phase(Chain.phase), mc: t,
      cluster: Chain.lastMask ? I18N.t('s2.cluster') : '',
    });
  }

  function updatePhaseCharts() {
    const s = Chain.sim; if (!s) return;
    const [t, unit] = s.mcTime();
    const ser = Chain.series;
    const n = Math.min(600, ser.t.length);
    const xs = ser.t.slice(-n), ms = ser.m.slice(-n), es = ser.e.slice(-n);
    const st = Chain.stats.summary();
    Plotly.react('plot-series', [
      { x: xs, y: ms, name: 'm', mode: 'lines', line: { color: '#23509c', width: 1.2 } },
      { x: xs, y: es, name: 'e', mode: 'lines', line: { color: '#b5321f', width: 1.2 }, yaxis: 'y2' },
    ], Object.assign({}, layoutBase, {
      title: { text: I18N.t('s2.seriesTitle', { unit: I18N.unit(unit), phase: I18N.phase(Chain.phase) }), font: { size: 13 } },
      xaxis: { title: { text: I18N.unit(unit) } }, yaxis: { title: { text: 'm' }, range: [-1.05, 1.05] },
      yaxis2: { title: { text: 'e' }, overlaying: 'y', side: 'right', range: [-2.05, 0.05] },
    }), { displayModeBar: false, responsive: true });
    if (st.n) {
      const nb = st.hist.length, x = [];
      for (let k = 0; k < nb; k++) x.push(-1 + 2 * k / (nb - 1));
      const tot = st.hist.reduce((a, b) => a + b, 0);
      Plotly.react('plot-hist', [{ x, y: st.hist.map(v => v / tot), type: 'bar', marker: { color: '#23509c' }, name: 'P(m)' }],
        Object.assign({}, layoutBase, { showlegend: false, margin: Object.assign({}, layoutBase.margin, { t: 50 }),
          title: { text: I18N.t('s2.histTitle', { n: st.n, mabs: st.mabs_mean.toFixed(4), mabsErr: fmt(st.mabs_err, 4), e: st.e_mean.toFixed(4), eErr: fmt(st.e_err, 4) }), font: { size: 12 } },
          xaxis: { title: { text: 'm' }, range: [-1.05, 1.05] }, yaxis: { title: { text: 'P(m)' } }, bargap: 0 }), { displayModeBar: false, responsive: true });
    } else {
      Plotly.react('plot-hist', [], Object.assign({}, layoutBase, { showlegend: false, margin: Object.assign({}, layoutBase.margin, { t: 50 }),
        title: { text: I18N.t('s2.histEmpty'), font: { size: 12 } }, xaxis: { title: { text: 'm' }, range: [-1.05, 1.05] }, yaxis: { title: { text: 'P(m)' } } }), { displayModeBar: false });
    }
    const traces = [
      { x: EXACT.T, y: EXACT.m, name: I18N.t('s2.mOnsager'), mode: 'lines', line: { color: '#23509c' } },
      { x: EXACT.T, y: EXACT.e, name: I18N.t('s2.eOnsager'), mode: 'lines', line: { color: '#b5321f' }, yaxis: 'y2' },
      { x: [s.T], y: [Math.abs(Chain.m)], name: I18N.t('s2.mNow'), mode: 'markers', marker: { color: '#23509c', size: 9, symbol: 'circle-open' } },
      { x: [s.T], y: [Chain.e], name: I18N.t('s2.eNow'), mode: 'markers', marker: { color: '#b5321f', size: 9, symbol: 'circle-open' }, yaxis: 'y2' },
    ];
    if (st.n) {
      traces.push({ x: [s.T], y: [st.mabs_mean], error_y: { type: 'data', array: [st.mabs_err || 0] }, name: I18N.t('s2.mMean', { L: s.L }), mode: 'markers', marker: { color: '#23509c', size: 10 } });
      traces.push({ x: [s.T], y: [st.e_mean], error_y: { type: 'data', array: [st.e_err || 0] }, name: I18N.t('s2.eMean', { L: s.L }), mode: 'markers', marker: { color: '#b5321f', size: 10 }, yaxis: 'y2' });
    }
    Plotly.react('plot-onsager', traces, Object.assign({}, layoutBase, {
      title: { text: I18N.t('s2.onsagerTitle'), font: { size: 13 } },
      xaxis: { title: { text: 'T' }, range: [0.8, 4] }, yaxis: { title: { text: '|m|' }, range: [0, 1.05] },
      yaxis2: { title: { text: 'e' }, overlaying: 'y', side: 'right', range: [-2.05, 0] },
      shapes: [{ type: 'line', x0: TC, x1: TC, y0: 0, y1: 1, xref: 'x', yref: 'paper', line: { color: '#999', dash: 'dot' } }],
      annotations: [{ x: TC, y: 0.02, xref: 'x', yref: 'paper', text: 'T<sub>c</sub>', showarrow: false, xanchor: 'left', yanchor: 'bottom', xshift: 3 }],
    }), { displayModeBar: false, responsive: true });
  }

  Site.onShow.phase = () => { lastFrame = 0; lastCharts = 0; drawPhaseFrame(); updatePhaseCharts(); };

  function bindSimControls() {
    const slider = $('T-slider'), input = $('T-input');
    let tTimer = null;
    const showT = T => {
      slider.value = T; input.value = T.toFixed(3);
      $('T-label').innerHTML = `T = ${T.toFixed(3)} = ${(T / TC).toFixed(3)} T<sub>c</sub>`;
    };
    const setT = T => { if (!Number.isFinite(T) || T <= 0) return; clearTimeout(tTimer); tTimer = null; Chain.setT(T); };
    slider.addEventListener('input', () => {
      const T = +slider.value; showT(T);
      clearTimeout(tTimer); tTimer = setTimeout(() => Chain.setT(T), 150);
    });
    slider.addEventListener('change', () => setT(+slider.value));
    input.addEventListener('change', () => setT(+input.value));
    document.querySelectorAll('#simpanel button[data-t]').forEach(b => b.addEventListener('click', () => {
      const T = +b.dataset.t * TC; showT(T); setT(T);
    }));
    $('btn-apply').addEventListener('click', () => {
      Chain.configure({
        L: +$('L-select').value, T: +input.value || TC, seed: +$('seed-input').value || 0,
        init: $('init-select').value, algorithm: $('alg-select').value,
        periodic: $('bc-select').value === 'periodic',
      });
      lastFrame = 0; lastCharts = 0;
    });
    $('btn-start').addEventListener('click', () => { Chain.running = true; });
    $('btn-pause').addEventListener('click', () => { Chain.running = false; });
    $('btn-step').addEventListener('click', () => { Chain.step(); lastFrame = 0; });
    $('btn-sampling').addEventListener('click', () => { Chain.startSampling(); });
    $('btn-equil').addEventListener('click', () => { Chain.requilibrate(); });
    $('alg-select').addEventListener('change', () => Chain.setAlgorithm($('alg-select').value));
    $('opt-cluster').addEventListener('change', () => { Chain.highlight = $('opt-cluster').checked; });
  }
  Site.bindSimControls = bindSimControls;

  // ------------------------------------------------------------------ scene switching
  Site.showScene = function (name) {
    if (!document.getElementById('scene-' + name)) name = 'lattice';
    App.state.scene = name;
    document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.scene === name));
    document.querySelectorAll('.scene').forEach(s => s.classList.toggle('hidden', s.id !== 'scene-' + name));
    $('simpanel').classList.toggle('hidden', name === 'lattice');
    if (Site.onShow[name]) Site.onShow[name]();
    lastStatus = 0;
  };

  // ------------------------------------------------------------------ animation loop
  function loop() {
    if (Chain.running && Chain.sim) Chain.tick(12);
    const now = performance.now();
    if (now - lastStatus > 120) { updateStatus(); lastStatus = now; }
    if (App.state.scene === 'phase') {
      if (now - lastFrame > 60) { drawPhaseFrame(); lastFrame = now; }
      if (now - lastCharts > 350) { updatePhaseCharts(); lastCharts = now; }
    }
    for (const fn of Site.onTick) { try { fn(now); } catch (e) { console.error(e); } }
    requestAnimationFrame(loop);
  }

  // ------------------------------------------------------------------ boot
  document.addEventListener('DOMContentLoaded', () => {
    Site.bindSimControls();
    Demo.bind();
    Chain.configure({ L: 128, T: TC, algorithm: 'wolff', init: 'up', periodic: true, seed: 1 });
    // warm up: a few Wolff flips from the ordered state give a critical-looking configuration at once
    for (let k = 0; k < 30; k++) Chain.sim.wolffStep(false);
    Chain.record();
    Chain.running = true;
    updateStatus();
    const tabs = document.querySelectorAll('#tabs button');
    tabs.forEach(b => b.addEventListener('click', () => Site.showScene(b.dataset.scene)));
    Demo.reset();
    let start = 'lattice';
    try { start = sessionStorage.getItem('ising.scene') || 'lattice'; sessionStorage.removeItem('ising.scene'); } catch (e) { /* ignore */ }
    Site.showScene(start);
    requestAnimationFrame(loop);
  });
})();
