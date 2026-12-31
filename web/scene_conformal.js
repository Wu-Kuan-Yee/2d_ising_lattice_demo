// Scene 5: original square vs its image under a conformal map, rendered in the browser; export via the server.
(function () {
  const $ = id => document.getElementById(id);
  const orig = $('conf-orig'), mapped = $('conf-mapped');
  let source = { spins: null, L: 0, T: 0, label: '' };   // what is being shown
  let params = {}, pending = false, lastRender = 0;

  function domainText(map) {
    if (map.name === 'mobius') return I18N.t('s5.domain.disc');
    return I18N.t('s5.domain.square', { x0: map.x0.toFixed(2), x1: (map.x0 + 1).toFixed(2), y0: map.y0.toFixed(2), y1: (map.y0 + 1).toFixed(2) });
  }

  function currentMap() {
    const fam = $('conf-map').value;
    return ConformalMaps.make(fam, params[fam] || {});
  }

  function buildParamControls() {
    const fam = $('conf-map').value, F = ConformalMaps.FAMILIES[fam];
    params[fam] = params[fam] || Object.assign({}, F.defaults);
    const box = $('conf-params'); box.innerHTML = '';
    for (const c of F.controls) {
      const lab = document.createElement('label');
      lab.innerHTML = `${I18N.t('s5.ctrl.' + c.key)}: <span class="mono" id="conf-val-${c.key}">${params[fam][c.key]}</span><input type="range" min="${c.min}" max="${c.max}" step="${c.step}" value="${params[fam][c.key]}">`;
      const inp = lab.querySelector('input');
      inp.addEventListener('input', () => { params[fam][c.key] = +inp.value; $('conf-val-' + c.key).textContent = (+inp.value).toFixed(2); schedule(); });
      box.appendChild(lab);
    }
  }

  function drawGridOriginal(ctx, map, L, every) {
    const W = orig.width;
    ctx.strokeStyle = 'rgba(214,39,40,0.9)'; ctx.lineWidth = 1;
    for (const line of map.gridLines(L, every, 2)) {
      ctx.beginPath();
      line.forEach((p, k) => { const x = (p[0] - map.x0) * W, y = (map.y0 + 1 - p[1]) * W; k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
      ctx.stroke();
    }
  }

  function render() {
    pending = false;
    if (!source.spins) return;
    const map = currentMap();
    const L = source.L;
    const cap = `${source.label}`;
    $('conf-orig-cap').textContent = cap;
    if (!map.valid()) { $('conf-readout').textContent = I18N.t('s5.invalid'); return; }
    // original (blank the corners for the disc domain)
    const octx = orig.getContext('2d');
    if (map.name === 'mobius') {
      const off = document.createElement('canvas'); off.width = off.height = orig.width;
      App.drawLattice(off, source.spins, L, null);
      octx.clearRect(0, 0, orig.width, orig.height);
      octx.save(); octx.beginPath(); octx.arc(orig.width / 2, orig.height / 2, orig.width / 2, 0, 2 * Math.PI); octx.clip();
      octx.drawImage(off, 0, 0); octx.restore();
    } else App.drawLattice(orig, source.spins, L, null);
    const t0 = performance.now();
    const res = ConformalMaps.renderMapped(map, source.spins, L, mapped.width, mapped.height, { magShade: $('conf-mag').checked, supersample: +$('conf-ss').value || 1 });
    const mctx = mapped.getContext('2d');
    mctx.clearRect(0, 0, mapped.width, mapped.height);
    mctx.putImageData(res.img, 0, 0);
    const every = Math.max(2, +$('conf-grid-every').value || 32);
    if ($('conf-grid').checked) {
      drawGridOriginal(octx, map, L, every);
      mctx.strokeStyle = 'rgba(214,39,40,0.9)'; mctx.lineWidth = 1;
      for (const line of map.gridLines(L, every, 150)) {
        mctx.beginPath();
        line.forEach((p, k) => { const w = map.forward(p[0], p[1]); const q = res.toPixel(w[0], w[1]); k ? mctx.lineTo(q[0], q[1]) : mctx.moveTo(q[0], q[1]); });
        mctx.stroke();
      }
    }
    const g = res.geom;
    const cellPx = res.ppu / L;   // output pixels per unit-length lattice cell before magnification
    const domain = domainText(map);
    $('conf-mapped-cap').textContent = I18N.t('s5.mappedCap', { formula: map.formula, domain });
    $('conf-readout').textContent = I18N.t('s5.readout', { formula: map.formula, domain, min: g.magMin.toFixed(3), max: g.magMax.toFixed(3), ratio: (g.magMax / g.magMin).toFixed(2),
      lo: (cellPx * g.magMin).toFixed(2), hi: (cellPx * g.magMax).toFixed(2),
      avg: res.supersample > 1 ? I18N.t('s5.avg', { n: res.supersample }) : I18N.t('s5.undersample'),
      ms: (performance.now() - t0).toFixed(0) });
  }

  function schedule() { if (pending) return; pending = true; requestAnimationFrame(render); }

  // keep both pictures inside the viewport: their height is limited to what remains below the control panel
  function fitCanvases() {
    if (App.state.scene !== 'conformal') return;
    const top = orig.getBoundingClientRect().top + window.scrollY;
    const h = Math.max(240, window.innerHeight - top - 56);
    orig.style.maxHeight = mapped.style.maxHeight = h + 'px';
  }

  function useFrame(f) {
    if ($('conf-source').value !== 'current' || App.state.scene !== 'conformal') return;
    const now = performance.now(); if (now - lastRender < 250) return; lastRender = now;
    source = { spins: f.spins, L: f.L, T: f.T, label: I18N.t('s5.label.live', { L: f.L, T: f.T.toFixed(3), Tc: (f.T / TC).toFixed(3), phase: I18N.phase(f.phase) }) };
    schedule();
  }

  async function loadSource() {
    const name = $('conf-source').value;
    if (name === 'current') { if (App.state.frame) { lastRender = 0; useFrame(App.state.frame); } return; }
    try {
      const r = await fetch(`/api/config/${encodeURIComponent(name)}/spins`);
      if (!r.ok) throw new Error(`${name}: ${r.status} ${await r.text()}`);
      const buf = new Uint8Array(await r.arrayBuffer());
      const nl = buf.indexOf(10), head = JSON.parse(new TextDecoder().decode(buf.subarray(0, nl)));
      const L = head.L, m = head.meta;
      source = { spins: App.unpackBits(buf.subarray(nl + 1), L * L), L, T: m.T, label: I18N.t('s5.label.saved', { name, L, T: (+m.T).toFixed(3), Tc: (+m.T_over_Tc).toFixed(3) }) };
      schedule();
    } catch (e) { App.error(e); }
  }

  function mapSpec() { const m = currentMap(); return { name: m.name, params: m.params }; }

  async function exportPair() {
    try {
      $('conf-files').textContent = I18N.t('s5.rendering');
      const r = await App.api('/api/conformal/export', { source: $('conf-source').value, map: mapSpec(), pixels_per_cell: +$('conf-ppc').value || 1, grid_every: $('conf-grid').checked ? +$('conf-grid-every').value : null });
      showFiles(r.files, I18N.t('s5.exported', { label: r.label, w: r.info.geometry.width, h: r.info.geometry.height }));
    } catch (e) { App.error(e); $('conf-files').textContent = ''; }
  }
  async function exportCompare() {
    try {
      $('conf-files').textContent = I18N.t('s5.rendering');
      const r = await App.api('/api/conformal/compare', { sources: [$('conf-cmpA').value, $('conf-cmpB').value], map: mapSpec(), pixels_per_cell: +$('conf-ppc').value || 1, grid_every: $('conf-grid').checked ? +$('conf-grid-every').value : null });
      showFiles(r.files, I18N.t('s5.exportedCompare', { label: r.label }));
    } catch (e) { App.error(e); $('conf-files').textContent = ''; }
  }
  function showFiles(files, head) {
    $('conf-files').innerHTML = App.esc(head) + ' → figures/<br>' +
      files.map(f => `<a href="/figures/${encodeURIComponent(f)}" target="_blank">${App.esc(f)}</a>`).join('<br>');
  }

  App.on('ready', () => {
    buildParamControls();
    $('conf-map').addEventListener('change', () => { buildParamControls(); schedule(); });
    ['conf-grid', 'conf-grid-every', 'conf-mag', 'conf-ss'].forEach(id => $(id).addEventListener('change', schedule));
    $('conf-source').addEventListener('change', loadSource);
    $('conf-export').addEventListener('click', exportPair);
    $('conf-compare').addEventListener('click', exportCompare);
    App.on('configs', list => {
      const opts = App.configOptions(list);
      $('conf-source').innerHTML = `<option value="current">${App.esc(I18N.t('s5.current'))}</option>` + opts;
      $('conf-cmpA').innerHTML = `<option value="current">${App.esc(I18N.t('s5.currentShort'))}</option>` + opts;
      $('conf-cmpB').innerHTML = `<option value="current">${App.esc(I18N.t('s5.currentShort'))}</option>` + opts;
      const a = list.find(c => /T1\.100Tc/.test(c.name) && /L1024/.test(c.name)), b = list.find(c => /T1\.000Tc/.test(c.name) && /L1024/.test(c.name));
      if (a) $('conf-cmpA').value = a.name; if (b) $('conf-cmpB').value = b.name;
    });
    App.on('frame', useFrame);
    App.on('scene', n => { if (n === 'conformal') { loadSource(); requestAnimationFrame(fitCanvases); } });
    window.addEventListener('resize', fitCanvases);
    $('conf-map').addEventListener('change', () => requestAnimationFrame(fitCanvases));
  });
})();
