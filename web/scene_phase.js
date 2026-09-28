// Scene 2: large lattice live view, snapshots, time series, magnetization histogram, Onsager reference.
(function () {
  const $ = id => document.getElementById(id);
  const canvas = $('main-canvas');
  const snaps = [null, null, null];
  let lastPlot = 0;
  const layoutBase = { margin: { l: 55, r: 50, t: 30, b: 60 }, font: { size: 12 }, paper_bgcolor: 'white', plot_bgcolor: 'white', showlegend: true, legend: { orientation: 'h', y: -0.28, font: { size: 10.5 } } };

  function drawFrame(f) {
    if (App.state.scene !== 'phase') return;
    App.drawLattice(canvas, f.spins, f.L, f.mask);
    const s = App.state.status;
    $('main-caption').textContent = `L = ${f.L} · T = ${f.T.toFixed(3)} (${(f.T / TC).toFixed(3)} Tc) · ${f.phase} · MC time ${f.mc_time}` +
      (f.mask ? ' · orange = last flipped cluster' : '') + ' · white = spin up, black = spin down';
  }

  function plots(s) {
    if (App.state.scene !== 'phase') return;
    const now = performance.now(); if (now - lastPlot < 400) return; lastPlot = now;
    const ser = s.series, unit = s.mc_unit;
    Plotly.react('plot-series', [
      { x: ser.t, y: ser.m, name: 'm', mode: 'lines', line: { color: '#23509c', width: 1.2 } },
      { x: ser.t, y: ser.e, name: 'e', mode: 'lines', line: { color: '#b5321f', width: 1.2 }, yaxis: 'y2' },
    ], Object.assign({}, layoutBase, { title: { text: `m and e per site vs MC ${unit} (${s.phase})`, font: { size: 13 } },
      xaxis: { title: { text: unit } }, yaxis: { title: { text: 'm' }, range: [-1.05, 1.05] }, yaxis2: { title: { text: 'e' }, overlaying: 'y', side: 'right', range: [-2.05, 0.05] } }), { displayModeBar: false, responsive: true });
    const st = s.stats || {};
    if (st.n) {
      const nb = st.hist.length, edges = [], x = [];
      for (let k = 0; k < nb; k++) x.push(-1 + 2 * k / (nb - 1));
      const tot = st.hist.reduce((a, b) => a + b, 0);
      Plotly.react('plot-hist', [{ x, y: st.hist.map(v => v / tot), type: 'bar', marker: { color: '#23509c' }, name: 'P(m)' }],
        Object.assign({}, layoutBase, { showlegend: false, margin: Object.assign({}, layoutBase.margin, { t: 50 }),
          title: { text: `distribution of m over ${st.n} samples<br>⟨|m|⟩ = ${st.mabs_mean.toFixed(4)} ± ${App.fmt(st.mabs_err, 4)} · ⟨e⟩ = ${st.e_mean.toFixed(4)} ± ${App.fmt(st.e_err, 4)}`, font: { size: 12 } },
          xaxis: { title: { text: 'm' }, range: [-1.05, 1.05] }, yaxis: { title: { text: 'P(m)' } }, bargap: 0 }), { displayModeBar: false, responsive: true });
    } else {
      Plotly.react('plot-hist', [], Object.assign({}, layoutBase, { showlegend: false, margin: Object.assign({}, layoutBase.margin, { t: 50 }),
        title: { text: 'distribution of m<br>press "Start sampling" to accumulate', font: { size: 12 } }, xaxis: { title: { text: 'm' }, range: [-1.05, 1.05] }, yaxis: { title: { text: 'P(m)' } } }), { displayModeBar: false });
    }
    const ex = App.state.exact;
    if (ex) {
      const traces = [
        { x: ex.T, y: ex.m, name: 'm(T) Onsager, L = ∞', mode: 'lines', line: { color: '#23509c' } },
        { x: ex.T, y: ex.e, name: 'e(T) Onsager, L = ∞', mode: 'lines', line: { color: '#b5321f' }, yaxis: 'y2' },
        { x: [s.T], y: [Math.abs(s.m)], name: '|m| now', mode: 'markers', marker: { color: '#23509c', size: 9, symbol: 'circle-open' } },
        { x: [s.T], y: [s.e], name: 'e now', mode: 'markers', marker: { color: '#b5321f', size: 9, symbol: 'circle-open' }, yaxis: 'y2' },
      ];
      if (st.n) {
        traces.push({ x: [s.T], y: [st.mabs_mean], error_y: { type: 'data', array: [st.mabs_err || 0] }, name: `⟨|m|⟩ (L=${s.L})`, mode: 'markers', marker: { color: '#23509c', size: 10 } });
        traces.push({ x: [s.T], y: [st.e_mean], error_y: { type: 'data', array: [st.e_err || 0] }, name: `⟨e⟩ (L=${s.L})`, mode: 'markers', marker: { color: '#b5321f', size: 10 }, yaxis: 'y2' });
      }
      Plotly.react('plot-onsager', traces, Object.assign({}, layoutBase, { title: { text: 'exact infinite-lattice curves vs this finite run', font: { size: 13 } },
        xaxis: { title: { text: 'T' }, range: [0.8, 4] }, yaxis: { title: { text: '|m|' }, range: [0, 1.05] }, yaxis2: { title: { text: 'e' }, overlaying: 'y', side: 'right', range: [-2.05, 0] },
        shapes: [{ type: 'line', x0: TC, x1: TC, y0: 0, y1: 1, xref: 'x', yref: 'paper', line: { color: '#999', dash: 'dot' } }],
        annotations: [{ x: TC, y: 0.02, xref: 'x', yref: 'paper', text: 'T<sub>c</sub>', showarrow: false, xanchor: 'left', yanchor: 'bottom', xshift: 3 }] }), { displayModeBar: false, responsive: true });
    }
  }

  function capture(slot) {
    const f = App.state.frame; if (!f) return;
    snaps[slot] = { spins: f.spins.slice(), L: f.L, T: f.T, phase: f.phase, mc_time: f.mc_time };
    const el = document.querySelector(`.snap[data-slot="${slot}"]`);
    App.drawLattice(el.querySelector('canvas'), f.spins, f.L, null);
    el.querySelector('.cap').innerHTML = `T = ${f.T.toFixed(3)} = ${(f.T / TC).toFixed(3)} T<sub>c</sub>, L = ${f.L}, ${f.phase}`;
  }

  App.on('ready', () => {
    document.querySelectorAll('.snap button').forEach(b => b.addEventListener('click', () => capture(+b.parentElement.dataset.slot)));
    App.on('frame', drawFrame);
    App.on('status', plots);
    App.on('scene', n => { if (n === 'phase') { lastPlot = 0; if (App.state.frame) drawFrame(App.state.frame); if (App.state.status) plots(App.state.status); } });
  });
})();
