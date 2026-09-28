// Scene 1: small lattice, single Metropolis updates with all the arithmetic shown.
(function () {
  const $ = id => document.getElementById(id);
  const canvas = $('demo-canvas');
  let state = null;

  function draw() {
    if (!state) return;
    const L = state.L, ctx = canvas.getContext('2d'), W = canvas.width, cell = W / L;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, W, W);
    for (let i = 0; i < L; i++) for (let j = 0; j < L; j++) {
      ctx.fillStyle = state.spins[i][j] > 0 ? '#ffffff' : '#111111';
      ctx.fillRect(j * cell, i * cell, cell, cell);
    }
    ctx.strokeStyle = '#bbb'; ctx.lineWidth = 1;
    for (let k = 0; k <= L; k++) { ctx.beginPath(); ctx.moveTo(k * cell, 0); ctx.lineTo(k * cell, W); ctx.stroke(); ctx.beginPath(); ctx.moveTo(0, k * cell); ctx.lineTo(W, k * cell); ctx.stroke(); }
    // arrows for spins when cells are large enough
    if (cell >= 18) {
      for (let i = 0; i < L; i++) for (let j = 0; j < L; j++) {
        const up = state.spins[i][j] > 0;
        ctx.strokeStyle = up ? '#555' : '#ccc'; ctx.lineWidth = Math.max(1, cell / 14);
        const cx = j * cell + cell / 2, cy = i * cell + cell / 2, h = cell * 0.3;
        ctx.beginPath(); ctx.moveTo(cx, cy + (up ? h : -h)); ctx.lineTo(cx, cy - (up ? h : -h)); ctx.stroke();
        ctx.beginPath(); const tip = cy - (up ? h : -h), d = up ? 1 : -1;
        ctx.moveTo(cx - h * 0.45, tip + d * h * 0.45); ctx.lineTo(cx, tip); ctx.lineTo(cx + h * 0.45, tip + d * h * 0.45); ctx.stroke();
      }
    }
    const last = state.last;
    if (last) {
      ctx.lineWidth = Math.max(2, cell / 8);
      for (const [a, b] of last.neighbours) { ctx.strokeStyle = '#3a7bd5'; ctx.strokeRect(b * cell + 2, a * cell + 2, cell - 4, cell - 4); }
      ctx.strokeStyle = last.accepted ? '#2a9d3a' : '#d62728';
      ctx.strokeRect(last.j * cell + 2, last.i * cell + 2, cell - 4, cell - 4);
    }
  }

  function describe() {
    const s = state, l = s.last;
    $('demo-T-label').innerHTML = `T = ${s.T.toFixed(3)} = ${(s.T / TC).toFixed(3)} T<sub>c</sub>`;
    $('demo-stats').textContent = `L = ${s.L} (${s.periodic ? 'periodic' : 'free'}), N = ${s.L * s.L} spins\n` +
      `E = ${s.energy}   e = E/N = ${s.energy_per_site.toFixed(4)}\nm = ${s.magnetization.toFixed(4)}\n` +
      `attempts ${s.attempts}, accepted ${s.accepted}` + (s.attempts ? ` (${(100 * s.accepted / s.attempts).toFixed(1)}%)` : '');
    if (!l) { $('demo-detail').textContent = 'no single-step details (run buttons use the compiled kernel)'; return; }
    const pTxt = l.dE <= 0 ? '1 (ΔE ≤ 0: always accepted)' : `exp(−${l.dE}/${l.T.toFixed(3)}) = ${l.p.toFixed(4)}`;
    $('demo-detail').textContent =
      `site (row ${l.i}, col ${l.j}):  s = ${l.s > 0 ? '+1' : '−1'}\n` +
      `neighbour sum h = ${l.h}   (${l.neighbours.length} neighbours, blue)\n` +
      `ΔE = 2 s h = ${l.dE}\n` +
      `acceptance p = min(1, e^(−ΔE/T)) = ${pTxt}\n` +
      (l.dE > 0 ? `random u = ${l.u.toFixed(4)}  →  ${l.accepted ? 'u < p: FLIP (green)' : 'u ≥ p: keep (red)'}` : `→ FLIP (green)`);
  }

  async function call(path, body) { try { state = await App.api(path, body); draw(); describe(); } catch (e) { App.error(e); } }

  function bind() {
    $('demo-reset').addEventListener('click', () => call('/api/demo/reset', { L: +$('demo-L').value, T: +$('demo-T').value, seed: +$('demo-seed').value, init: $('demo-init').value, periodic: $('demo-bc').value === 'periodic' }));
    $('demo-step').addEventListener('click', () => call('/api/demo/step', { site: null }));
    $('demo-run10').addEventListener('click', () => call('/api/demo/run', { n: 10 }));
    $('demo-run100').addEventListener('click', () => call('/api/demo/run', { n: 100 }));
    $('demo-sweep').addEventListener('click', () => call('/api/demo/run', { n: state ? state.L * state.L : 144 }));
    $('demo-sweep100').addEventListener('click', () => call('/api/demo/run', { n: state ? 100 * state.L * state.L : 14400 }));
    $('demo-T').addEventListener('input', () => { const T = +$('demo-T').value; $('demo-T-label').innerHTML = `T = ${T.toFixed(3)} = ${(T / TC).toFixed(3)} T<sub>c</sub>`; });
    $('demo-T').addEventListener('change', () => call('/api/demo/T', { T: +$('demo-T').value }));
    document.querySelectorAll('button[data-dt]').forEach(b => b.addEventListener('click', () => {
      const T = b.dataset.dt === 'tc' ? TC : +b.dataset.dt;
      $('demo-T').value = T; call('/api/demo/T', { T });
    }));
    canvas.addEventListener('click', ev => {
      if (!state) return;
      const r = canvas.getBoundingClientRect(), cell = r.width / state.L;
      const j = Math.floor((ev.clientX - r.left) / cell), i = Math.floor((ev.clientY - r.top) / cell);
      call('/api/demo/step', { site: [i, j] });
    });
  }

  App.on('ready', () => { bind(); call('/api/demo'); });
})();
