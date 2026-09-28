// Scene 4: zoom crop and majority-rule block spins.
(function () {
  const $ = id => document.getElementById(id);

  function panel(title, cap) {
    const d = document.createElement('div'); d.className = 'cell';
    const c = document.createElement('canvas'); c.width = c.height = Math.round(320 * (window.devicePixelRatio || 1));
    d.appendChild(c);
    const t = document.createElement('div'); t.className = 'cap'; t.innerHTML = `<b>${title}</b><br>${cap}`; d.appendChild(t);
    $('coarse-panels').appendChild(d);
    return c;
  }

  let busy = false, lastRun = 0, lastCfg = '';
  async function run() {
    const src = $('coarse-source').value, b = +$('coarse-b').value, levels = +$('coarse-levels').value;
    if (busy) return;
    busy = true; lastRun = performance.now();
    try {
      const r = await App.api('/api/coarse', { source: src, b, levels });
      $('coarse-panels').innerHTML = '';
      const m = r.meta, T = m.T, L0 = r.levels[0].L;
      $('coarse-info').textContent = `${m.origin} — L = ${L0}, T = ${(+T).toFixed(3)} = ${(T / TC).toFixed(3)} Tc, ${m.algorithm}, ${m.phase || m.status || ''}\nrule: ${r.rule}, b = ${b}`;
      const lv = r.levels.map(x => ({ L: x.L, spins: App.unpackBits(App.packedToBytes(x.spins), x.L * x.L) }));
      App.drawLattice(panel('original', `L = ${L0}`), lv[0].spins, L0, null);
      const frac = { '1/2': 2, '1/3': 3, '1/4': 4, '1/8': 8 }[$('crop-size').value];
      const size = Math.floor(L0 / frac), i0 = Math.floor((L0 - size) / 2);
      App.drawLattice(panel('zoom', `central ${size}×${size} sub-square magnified ×${frac}`), lv[0].spins, L0, null, { crop: { i: i0, j: i0, size } });
      for (let k = 1; k < lv.length; k++) App.drawLattice(panel(`block spins ×${k}`, `b = ${b} majority rule applied ${k}×: ${lv[k].L}×${lv[k].L} block spins, each shown at ${Math.pow(b, k)}× size`), lv[k].spins, lv[k].L, null);
    } catch (e) { App.error(e); }
    busy = false;
  }

  App.on('ready', () => {
    $('coarse-run').addEventListener('click', run);
    // the live configuration keeps changing: refresh the panels every 2 s while the chain runs, and at once
    // after a change of T / L / algorithm (the source stays "current configuration")
    App.on('status', s => {
      if (App.state.scene !== 'coarse' || $('coarse-source').value !== 'current' || !$('coarse-auto').checked) return;
      const cfg = [s.L, s.T, s.algorithm, s.seed].join('|');
      const changed = cfg !== lastCfg; lastCfg = cfg;
      if (changed || (s.running && performance.now() - lastRun > 2000)) run();
    });
    ['coarse-b', 'coarse-levels', 'crop-size'].forEach(id => $(id).addEventListener('change', run));
    App.on('configs', list => {
      const sel = $('coarse-source');
      sel.innerHTML = '<option value="current">current configuration</option>' + App.configOptions(list);
    });
    App.on('scene', n => { if (n === 'coarse' && !$('coarse-panels').children.length && App.state.frame) run(); });
  });
})();
