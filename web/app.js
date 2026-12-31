// Core: WebSocket link to the simulation worker, shared state, lattice drawing, simulation controls.
const TC = 2 / Math.log(1 + Math.SQRT2);
const App = {
  state: { status: null, frame: null, scene: 'lattice', exact: null, configs: [], dragging: false },
  handlers: {},
  on(ev, fn) { (this.handlers[ev] = this.handlers[ev] || []).push(fn); },
  emit(ev, arg) { (this.handlers[ev] || []).forEach(fn => { try { fn(arg); } catch (e) { console.error(e); App.error(e); } }); },
  send(cmd) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(cmd)); },
  async api(path, body, method) {
    const opt = body !== undefined ? { method: method || 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {};
    const r = await fetch(path, opt);
    if (!r.ok) { let t = await r.text(); try { t = JSON.parse(t).detail || t; } catch (e) {} throw new Error(`${path}: ${r.status} ${t}`); }
    return r.json();
  },
  error(e) { const el = document.getElementById('err'); el.textContent = e ? String(e.message || e) : ''; if (e) setTimeout(() => { if (el.textContent === String(e.message || e)) el.textContent = ''; }, 8000); },
  fmt(x, d) { return (x === null || x === undefined || Number.isNaN(x)) ? '–' : (+x).toFixed(d === undefined ? 4 : d); },
  // HTML-escape text that comes from files (configuration names, metadata) before it goes into innerHTML
  esc(s) { return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]); },
  // <option> list for a set of saved configurations
  configOptions(list) { return list.map(c => `<option value="${App.esc(c.name)}">${App.esc(c.name)}</option>`).join(''); },
};

// ---------------------------------------------------------------- bit packing / drawing
App.unpackBits = function (bytes, n) {
  const out = new Uint8Array(n);
  for (let k = 0; k < n; k++) out[k] = (bytes[k >> 3] >> (7 - (k & 7))) & 1;
  return out;
};
App.packedToBytes = function (b64) { const s = atob(b64); const a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; };

const _offscreen = new Map();
// Draw an L x L lattice (Uint8Array of 0/1, row-major) on a canvas; ``mask`` marks the last Wolff cluster,
// ``opts.crop = {i, j, size}`` shows a sub-square magnified to the full canvas.
App.drawLattice = function (canvas, spins, L, mask, opts) {
  opts = opts || {};
  if (!spins) return;
  let off = _offscreen.get(canvas);
  if (!off || off.width !== L) { off = document.createElement('canvas'); off.width = off.height = L; _offscreen.set(canvas, off); }
  const octx = off.getContext('2d');
  const img = octx.createImageData(L, L), d = img.data;
  const n = L * L;
  for (let k = 0; k < n; k++) {
    const o = 4 * k, s = spins[k];
    if (mask && mask[k]) { if (s) { d[o] = 255; d[o + 1] = 120; d[o + 2] = 60; } else { d[o] = 170; d[o + 1] = 30; d[o + 2] = 10; } }
    else { d[o] = d[o + 1] = d[o + 2] = s ? 255 : 0; }
    d[o + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  // draw at the device resolution of the element's CSS box (no resampling by the browser afterwards):
  // crisp site squares when magnifying, area-averaged grey when the lattice is finer than the pixels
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
};

// ---------------------------------------------------------------------------- websocket
App.connect = function () {
  const ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');
  ws.binaryType = 'arraybuffer';
  this.ws = ws;
  const conn = document.getElementById('st-conn');
  ws.onopen = () => { conn.textContent = I18N.t('st.connected'); conn.className = 'chip ok'; };
  ws.onclose = () => { conn.textContent = I18N.t('st.disconnected'); conn.className = 'chip bad'; setTimeout(() => App.connect(), 1500); };
  ws.onmessage = (ev) => {
    if (typeof ev.data === 'string') {
      const msg = JSON.parse(ev.data);
      if (msg.type === 'status') { App.state.status = msg; App.updateStatusBar(msg); App.emit('status', msg); }
      else if (msg.type === 'error') App.error(new Error(I18N.t('app.workerError', { text: msg.text.split('\n').slice(-2).join(' ') })));
    } else {
      const bytes = new Uint8Array(ev.data);
      let nl = bytes.indexOf(10);
      const header = JSON.parse(new TextDecoder().decode(bytes.subarray(0, nl)));
      const L = header.L, n = L * L, nb = Math.ceil(n / 8);
      const spins = App.unpackBits(bytes.subarray(nl + 1, nl + 1 + nb), n);
      const mask = header.mask ? App.unpackBits(bytes.subarray(nl + 1 + nb, nl + 1 + 2 * nb), n) : null;
      App.state.frame = { L, T: header.T, phase: header.phase, mc_time: header.mc_time, spins, mask };
      App.emit('frame', App.state.frame);
    }
  };
};

App.updateStatusBar = function (s) {
  const ph = document.getElementById('st-phase');
  ph.textContent = (s.running ? '▶ ' : '❚❚ ') + (s.phase === 'sampling' ? I18N.t('st.sampling') : I18N.t('st.equilibrating'));
  ph.className = 'chip ' + (s.phase === 'sampling' ? 'ok' : 'warn');
  document.getElementById('st-T').textContent = `T = ${s.T.toFixed(3)} = ${s.T_over_Tc.toFixed(3)} Tc`;
  document.getElementById('st-L').textContent = I18N.t('st.L', { L: s.L, bc: s.periodic ? I18N.t('st.periodic') : I18N.t('st.free'), seed: s.seed });
  document.getElementById('st-alg').textContent = I18N.algorithm(s.algorithm);
  const timeTxt = s.mc_unit === 'sweeps' ? I18N.t('st.sweeps', { n: s.mc_time.toFixed(0) }) : I18N.t('st.clusterFlips', { n: s.mc_time, eq: s.equivalent_sweeps.toFixed(1) });
  let srcTxt = '';
  if (s.source && s.source !== 'fresh') {
    const m = /^loaded: (.*)$/.exec(s.source);
    srcTxt = ' · ' + (m ? I18N.t('st.loadedSource', { name: m[1] }) : s.source);
  }
  document.getElementById('st-time').textContent = timeTxt + srcTxt;
  document.getElementById('st-obs').textContent = `e = ${App.fmt(s.e, 4)}, m = ${App.fmt(s.m, 4)}`;
  let rate = s.running ? `${s.rate_units_per_s.toFixed(0)} ${I18N.unit(s.mc_unit)}/s` : I18N.t('st.paused');
  if (s.phase === 'sampling' && s.sample_units) rate += I18N.t('st.measuring', { n: s.sample_units, unit: I18N.unit(s.mc_unit) });
  if (s.algorithm === 'wolff' && s.last_cluster_frac != null) rate += I18N.t('st.clusterFrac', { p: (100 * s.last_cluster_frac).toFixed(1) });
  if (s.algorithm === 'metropolis' && s.acceptance != null) rate += I18N.t('st.acceptance', { p: (100 * s.acceptance).toFixed(1) });
  document.getElementById('st-rate').textContent = rate;
  if (!App.state.dragging) {
    document.getElementById('T-slider').value = s.T;
    document.getElementById('T-input').value = s.T.toFixed(3);
    document.getElementById('T-label').innerHTML = `T = ${s.T.toFixed(3)} = ${s.T_over_Tc.toFixed(3)} T<sub>c</sub>`;
  }
};

// ------------------------------------------------------------------------ sim controls
App.bindSimControls = function () {
  const $ = id => document.getElementById(id);
  const slider = $('T-slider'), input = $('T-input');
  let tTimer = null;
  const showT = (T) => { slider.value = T; input.value = T.toFixed(3); $('T-label').innerHTML = `T = ${T.toFixed(3)} = ${(T / TC).toFixed(3)} T<sub>c</sub>`; };
  // slider drags are debounced; a preset button or a typed value is sent at once and cancels any pending drag value,
  // so a stale slider position can never overwrite the temperature that was set explicitly
  const sendT = (T) => { clearTimeout(tTimer); tTimer = setTimeout(() => App.send({ cmd: 'set_T', T }), 120); };
  const setT = (T) => { if (!Number.isFinite(T) || T <= 0) return; clearTimeout(tTimer); tTimer = null; showT(T); App.send({ cmd: 'set_T', T }); };
  slider.addEventListener('input', () => { App.state.dragging = true; const T = +slider.value; showT(T); sendT(T); });
  slider.addEventListener('change', () => { App.state.dragging = false; });
  input.addEventListener('change', () => setT(+input.value));
  // note: HTML lower-cases attribute names, so data-t is read as dataset.t
  document.querySelectorAll('#simpanel button[data-t]').forEach(b => b.addEventListener('click', () => setT(+b.dataset.t * TC)));
  $('btn-apply').addEventListener('click', () => App.send({ cmd: 'configure', L: +$('L-select').value, T: +input.value, seed: +$('seed-input').value, init: $('init-select').value, algorithm: $('alg-select').value, periodic: $('bc-select').value === 'periodic' }));
  $('btn-start').addEventListener('click', () => App.send({ cmd: 'start' }));
  $('btn-pause').addEventListener('click', () => App.send({ cmd: 'pause' }));
  $('btn-step').addEventListener('click', () => App.send({ cmd: 'step', n: 1 }));
  $('btn-sampling').addEventListener('click', () => App.send({ cmd: 'phase', phase: 'sampling' }));
  $('btn-equil').addEventListener('click', () => App.send({ cmd: 'phase', phase: 'equilibrating' }));
  $('alg-select').addEventListener('change', () => App.send({ cmd: 'set_algorithm', algorithm: $('alg-select').value }));
  $('speed-select').addEventListener('change', () => App.send({ cmd: 'options', speed: +$('speed-select').value }));
  $('opt-cluster').addEventListener('change', () => App.send({ cmd: 'options', highlight_cluster: $('opt-cluster').checked }));
  $('btn-save').addEventListener('click', async () => {
    try { const r = await App.api('/api/save', { name: null }); $('save-hint').textContent = I18N.t('app.saveHint', { name: r.name }); await App.refreshConfigs(); }
    catch (e) { App.error(e); }
  });
  $('load-select').addEventListener('change', async () => {
    const name = $('load-select').value; if (!name) return;
    try { await App.api('/api/load', { name }); $('save-hint').textContent = I18N.t('app.loadHint', { name }); } catch (e) { App.error(e); }
    $('load-select').value = '';
  });
  const synced = {};
  App.on('status', s => {
    // a selector follows the worker only when *its own* value changes on the worker (apply / load /
    // algorithm switch); syncing everything on every status used to overwrite a freshly chosen L the
    // moment the select lost focus, i.e. right before the click on "Apply" was registered
    const cur = { 'L-select': String(s.L), 'alg-select': s.algorithm, 'bc-select': s.periodic ? 'periodic' : 'free', 'init-select': s.init, 'seed-input': String(s.seed) };
    for (const id in cur) if (synced[id] !== cur[id]) { $(id).value = cur[id]; synced[id] = cur[id]; }
  });
};

App.refreshConfigs = async function () {
  try {
    const list = await App.api('/api/configs');
    App.state.configs = list;
    const sel = document.getElementById('load-select');
    sel.innerHTML = `<option value="">${App.esc(I18N.t('sim.loadSaved'))}</option>` + App.configOptions(list);
    App.emit('configs', list);
  } catch (e) { App.error(e); }
};

// ----------------------------------------------------------------------------- scenes
App.showScene = function (name) {
  App.state.scene = name;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.scene === name));
  document.querySelectorAll('.scene').forEach(s => s.classList.toggle('hidden', s.id !== 'scene-' + name));
  document.getElementById('simpanel').classList.toggle('hidden', name === 'lattice');
  App.emit('scene', name);
};

window.addEventListener('DOMContentLoaded', async () => {
  document.querySelectorAll('#tabs button').forEach(b => b.addEventListener('click', () => App.showScene(b.dataset.scene)));
  App.bindSimControls();
  App.connect();
  App.refreshConfigs();
  try { App.state.exact = await App.api('/api/exact'); App.emit('exact', App.state.exact); } catch (e) { App.error(e); }
  App.emit('ready');
  let startScene = 'lattice';
  try { startScene = sessionStorage.getItem('ising.scene') || 'lattice'; sessionStorage.removeItem('ising.scene'); } catch (e) { /* ignore */ }
  if (!document.getElementById('scene-' + startScene)) startScene = 'lattice';
  App.showScene(startScene);
});
