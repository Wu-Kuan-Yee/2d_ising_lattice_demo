// Conformal maps used by the browser-side renderer.  Same definitions as ising/conformal.py:
// the L x L lattice sits on the unit square with bottom-left corner (x0, y0); row 0 is the top row.
// Every map provides forward, inverse, magnification |f'|, inDomain, boundary polyline, and a
// parameter description for the UI.
(function () {
  const TWO_PI = 2 * Math.PI;
  function cpow(re, im, p) {           // principal branch of z^p
    const r = Math.hypot(re, im), th = Math.atan2(im, re);
    const rp = Math.pow(r, p), a = p * th;
    return [rp * Math.cos(a), rp * Math.sin(a)];
  }
  function cexp(re, im) { const e = Math.exp(re); return [e * Math.cos(im), e * Math.sin(im)]; }
  function clog(re, im) { return [Math.log(Math.hypot(re, im)), Math.atan2(im, re)]; }
  function cdiv(ar, ai, br, bi) { const d = br * br + bi * bi; return [(ar * br + ai * bi) / d, (ai * br - ar * bi) / d]; }

  const SquareDomain = {
    inDomain(x, y) { return x >= this.x0 && x <= this.x0 + 1 && y >= this.y0 && y <= this.y0 + 1; },
    boundary(n) {
      const pts = [];
      for (let k = 0; k < n; k++) pts.push([this.x0 + k / n, this.y0]);
      for (let k = 0; k < n; k++) pts.push([this.x0 + 1, this.y0 + k / n]);
      for (let k = 0; k < n; k++) pts.push([this.x0 + 1 - k / n, this.y0 + 1]);
      for (let k = 0; k < n; k++) pts.push([this.x0, this.y0 + 1 - k / n]);
      pts.push([this.x0, this.y0]);
      return pts;
    },
    gridLines(L, every, n) {
      const lines = [];
      n = n || 120;
      for (let k = 0; k <= L; k += every) {
        const c = k / L, v = [], h = [];
        for (let t = 0; t <= n; t++) { v.push([this.x0 + c, this.y0 + t / n]); h.push([this.x0 + t / n, this.y0 + 1 - c]); }
        lines.push(v, h);
      }
      return lines;
    },
    domainText() { return `square [${this.x0.toFixed(2)}, ${(this.x0 + 1).toFixed(2)}] × [${this.y0.toFixed(2)}, ${(this.y0 + 1).toFixed(2)}]`; },
  };

  function PowerMap(params) {
    const a = +params.a, p = +params.p;
    return Object.assign(Object.create(SquareDomain), {
      name: 'power', params: { a, p }, x0: a, y0: -0.5,
      formula: `w = z^${p}`,
      valid() { return a > 0 && p * Math.atan(0.5 / a) < Math.PI; },
      forward(x, y) { return cpow(x, y, p); },
      inverse(u, v) { return cpow(u, v, 1 / p); },
      mag(x, y) { return p * Math.pow(Math.hypot(x, y), p - 1); },
    });
  }
  function ExpMap(params) {
    const s = +params.s;
    return Object.assign(Object.create(SquareDomain), {
      name: 'exp', params: { s }, x0: 0, y0: -0.5,
      formula: `w = exp(${s} z)`,
      valid() { return s > 0 && s < TWO_PI; },
      forward(x, y) { return cexp(s * x, s * y); },
      inverse(u, v) { const l = clog(u, v); return [l[0] / s, l[1] / s]; },
      mag(x, y) { return s * Math.exp(s * x); },
    });
  }
  function InversionMap(params) {          // Möbius map behind the classic notched half-disc pictures
    const d = +params.d, z0 = 0.5 + d;
    return Object.assign(Object.create(SquareDomain), {
      name: 'inversion', params: { d }, x0: -0.5, y0: -0.5,
      formula: `w = 1/(z₀ − z), z₀ = ${z0.toFixed(2)}`,
      valid() { return d > 0; },
      forward(x, y) { return cdiv(1, 0, z0 - x, -y); },
      inverse(u, v) { const q = cdiv(1, 0, u, v); return [z0 - q[0], -q[1]]; },
      mag(x, y) { const dx = z0 - x; return 1 / (dx * dx + y * y); },
    });
  }
  function MobiusMap(params) {
    const cr = +params.c_re, ci = +params.c_im, c2 = cr * cr + ci * ci;
    return {
      name: 'mobius', params: { c_re: cr, c_im: ci }, x0: -0.5, y0: -0.5,
      formula: `w = (ζ − c)/(1 − c̄ ζ), ζ = 2z, c = ${cr} ${ci >= 0 ? '+' : '−'} ${Math.abs(ci)}i`,
      valid() { return c2 < 1; },
      inDomain(x, y) { return x * x + y * y <= 0.25; },
      forward(x, y) { const zr = 2 * x, zi = 2 * y; return cdiv(zr - cr, zi - ci, 1 - (cr * zr + ci * zi), -(cr * zi - ci * zr)); },
      inverse(u, v) { const q = cdiv(u + cr, v + ci, 1 + (cr * u + ci * v), (cr * v - ci * u)); return [q[0] / 2, q[1] / 2]; },
      mag(x, y) { const zr = 2 * x, zi = 2 * y; const dr = 1 - (cr * zr + ci * zi), di = -(cr * zi - ci * zr); return 2 * (1 - c2) / (dr * dr + di * di); },
      boundary(n) { const pts = []; for (let k = 0; k <= n; k++) { const t = TWO_PI * k / n; pts.push([0.5 * Math.cos(t), 0.5 * Math.sin(t)]); } return pts; },
      gridLines(L, every, n) { return SquareDomain.gridLines.call(this, L, every, n).map(line => line.filter(p => p[0] * p[0] + p[1] * p[1] <= 0.25)).filter(l => l.length > 1); },
      domainText() { return 'disc |z| ≤ ½ inscribed in the square'; },
    };
  }

  const FAMILIES = {
    inversion: { make: InversionMap, defaults: { d: 0.5 },
      controls: [{ key: 'd', label: 'pole distance d from the right edge (z₀ = ½ + d)', min: 0.1, max: 3, step: 0.01 }] },
    power: { make: PowerMap, defaults: { a: 0.5, p: 2 },
      controls: [{ key: 'a', label: 'offset a (distance of the square from the origin)', min: 0.05, max: 2, step: 0.01 },
                 { key: 'p', label: 'exponent p', min: 1, max: 3, step: 0.05 }] },
    exp: { make: ExpMap, defaults: { s: 2.5 },
      controls: [{ key: 's', label: 'scale s (radial range e^s)', min: 0.2, max: 6.2, step: 0.05 }] },
    mobius: { make: MobiusMap, defaults: { c_re: 0.5, c_im: 0 },
      controls: [{ key: 'c_re', label: 'Re c', min: -0.95, max: 0.95, step: 0.01 },
                 { key: 'c_im', label: 'Im c', min: -0.95, max: 0.95, step: 0.01 }] },
  };

  // geometry of the image: bounding box from the mapped boundary, min/max magnification
  function geometry(map) {
    const pts = map.boundary(1500);
    let umin = Infinity, umax = -Infinity, vmin = Infinity, vmax = -Infinity, mmin = Infinity, mmax = 0;
    for (const [x, y] of pts) {
      const w = map.forward(x, y);
      if (w[0] < umin) umin = w[0]; if (w[0] > umax) umax = w[0];
      if (w[1] < vmin) vmin = w[1]; if (w[1] > vmax) vmax = w[1];
      const m = map.mag(x, y); if (m < mmin) mmin = m; if (m > mmax) mmax = m;
    }
    return { umin, umax, vmin, vmax, magMin: mmin, magMax: mmax };
  }

  // Render spins (Uint8Array of 0/1, row-major, L x L) through the map into an ImageData of size W x H.
  // opts.supersample = n averages an n x n grid of sub-pixels (area sampling): where the map shrinks
  // lattice cells below one screen pixel the picture turns grey instead of aliasing into speckle.
  function renderMapped(map, spins, L, W, H, opts) {
    opts = opts || {};
    const g = geometry(map);
    const bw = g.umax - g.umin, bh = g.vmax - g.vmin;
    const ppu = Math.min(W / bw, H / bh) * 0.98;
    const offx = (W - bw * ppu) / 2, offy = (H - bh * ppu) / 2;
    const img = new ImageData(W, H), d = img.data;
    const shade = !!opts.magShade, lmin = Math.log(g.magMin), lmax = Math.log(g.magMax);
    const n = Math.max(1, Math.min(4, Math.round(opts.supersample || 1))), n2 = n * n;
    for (let py = 0; py < H; py++) {
      for (let px = 0; px < W; px++) {
        let r = 0, gg = 0, b = 0, cover = 0;
        for (let sy = 0; sy < n; sy++) {
          const v = g.vmax - (py + (sy + 0.5) / n - offy) / ppu;
          for (let sx = 0; sx < n; sx++) {
            const u = g.umin + (px + (sx + 0.5) / n - offx) / ppu;
            const z = map.inverse(u, v);
            const x = z[0], y = z[1];
            if (!(x === x) || !map.inDomain(x, y)) continue;
            let j = Math.floor((x - map.x0) * L), i = Math.floor((map.y0 + 1 - y) * L);
            if (i < 0) i = 0; if (i >= L) i = L - 1; if (j < 0) j = 0; if (j >= L) j = L - 1;
            const s = spins[i * L + j];
            cover++;
            if (shade) {
              const t = (Math.log(map.mag(x, y)) - lmin) / Math.max(1e-9, lmax - lmin);   // 0..1
              // up: warm light, down: cool dark; magnification shifts hue slightly
              if (s) { r += 255; gg += 245 - 60 * t; b += 225 - 120 * t; } else { r += 20 + 40 * t; gg += 30 + 40 * t; b += 60 + 120 * t; }
            } else if (s) { r += 255; gg += 255; b += 255; }
          }
        }
        const o = 4 * (py * W + px);
        if (!cover) { d[o + 3] = 0; continue; }
        d[o] = r / cover; d[o + 1] = gg / cover; d[o + 2] = b / cover; d[o + 3] = 255 * cover / n2;
      }
    }
    return { img, geom: g, ppu, offx, offy, supersample: n, toPixel(u, v) { return [offx + (u - g.umin) * ppu, offy + (g.vmax - v) * ppu]; } };
  }

  window.ConformalMaps = { FAMILIES, make(name, params) { const f = FAMILIES[name]; return f.make(Object.assign({}, f.defaults, params || {})); }, geometry, renderMapped };
})();
