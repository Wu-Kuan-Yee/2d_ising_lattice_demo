// Browser-side 2D Ising simulation engine for the static demo page.
// Same model and conventions as the Python version: J = k_B = 1, h = 0, square lattice,
// Metropolis checkerboard sweeps and Wolff single-cluster flips, periodic or free boundaries.
(function () {
  const TC = 2 / Math.log(1 + Math.SQRT2);

  // small, fast, seedable PRNG (mulberry32)
  function mulberry32(seed) {
    let a = (seed >>> 0) || 1;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  class IsingSim {
    constructor(opts) { this.reset(opts || {}); }

    reset(opts) {
      const o = opts || {};
      this.L = Math.max(2, Math.floor(o.L || 64));
      this.T = +(o.T > 0 ? o.T : TC);
      this.algorithm = o.algorithm === 'metropolis' ? 'metropolis' : 'wolff';
      this.periodic = o.periodic !== false;
      this.init = o.init || 'up';
      this.seed = o.seed === undefined ? 1 : (o.seed | 0);
      this.N = this.L * this.L;
      this.rng = mulberry32(this.seed);
      this.spins = new Int8Array(this.N);
      if (this.init === 'random') {
        for (let k = 0; k < this.N; k++) this.spins[k] = this.rng() < 0.5 ? -1 : 1;
      } else {
        this.spins.fill(this.init === 'down' ? -1 : 1);
      }
      this.sweeps = 0;            // Metropolis sweeps
      this.cluster_flips = 0;     // Wolff cluster flips
      this.flipped_sites = 0;     // sites flipped by Wolff
      this.accepted = 0;          // accepted Metropolis flips
      this._stack = new Int32Array(this.N);
    }

    setTemperature(T) { this.T = +T; }
    setAlgorithm(a) { this.algorithm = a === 'metropolis' ? 'metropolis' : 'wolff'; }

    // ---- observables
    energy() {
      const L = this.L, s = this.spins, p = this.periodic;
      let sum = 0;
      for (let i = 0; i < L; i++) {
        const row = i * L, down = (i + 1 < L ? i + 1 : (p ? 0 : -1)) * L;
        for (let j = 0; j < L; j++) {
          const idx = row + j, si = s[idx];
          if (j + 1 < L) sum += si * s[idx + 1];
          else if (p) sum += si * s[row];
          if (down >= 0) sum += si * s[down + j];
        }
      }
      return -sum;
    }
    energyPerSite() { return this.energy() / this.N; }
    magnetization() {
      let sum = 0;
      for (let k = 0; k < this.N; k++) sum += this.spins[k];
      return sum / this.N;
    }
    equivalentSweeps() { return this.sweeps + this.flipped_sites / this.N; }
    mcTime() {
      return this.algorithm === 'metropolis' ? [this.sweeps, 'sweeps'] : [this.cluster_flips, 'cluster flips'];
    }
    // fixed number of MC units that amount to about one equivalent sweep
    unitsPerSweep() {
      if (this.algorithm === 'metropolis' || this.cluster_flips === 0) return 1;
      const meanCluster = Math.max(1, this.flipped_sites / this.cluster_flips);
      return Math.max(1, Math.round(this.N / meanCluster));
    }

    // ---- local arithmetic (for the single-flip demo and Metropolis updates)
    localField(i, j) {
      const L = this.L, s = this.spins, p = this.periodic;
      let h = 0;
      h += i > 0 ? s[(i - 1) * L + j] : (p ? s[(L - 1) * L + j] : 0);
      h += i + 1 < L ? s[(i + 1) * L + j] : (p ? s[j] : 0);
      h += j > 0 ? s[i * L + j - 1] : (p ? s[i * L + L - 1] : 0);
      h += j + 1 < L ? s[i * L + j + 1] : (p ? s[i * L] : 0);
      return h;
    }
    neighboursOf(i, j) {
      const L = this.L, p = this.periodic, out = [];
      if (i > 0) out.push([i - 1, j]); else if (p) out.push([L - 1, j]);
      if (i + 1 < L) out.push([i + 1, j]); else if (p) out.push([0, j]);
      if (j > 0) out.push([i, j - 1]); else if (p) out.push([i, L - 1]);
      if (j + 1 < L) out.push([i, j + 1]); else if (p) out.push([i, 0]);
      return out;
    }

    // one Metropolis attempt at a chosen site; returns the full arithmetic (no counters updated)
    singleStep(i, j) {
      const L = this.L, s = this.spins[i * L + j], h = this.localField(i, j), dE = 2 * s * h;
      const p = dE <= 0 ? 1 : Math.exp(-dE / this.T);
      const u = this.rng();
      const accepted = dE <= 0 || u < p;
      if (accepted) this.spins[i * L + j] = -s;
      return { i, j, s, h, dE, p, u, accepted, neighbours: this.neighboursOf(i, j) };
    }

    // one checkerboard Metropolis sweep (each site visited once)
    metropolisSweep() {
      const L = this.L, s = this.spins, T = this.T, p = this.periodic;
      const ptab = new Float64Array(9);
      for (let d = 0; d < 9; d++) ptab[d] = Math.exp(-d / T);
      let acc = 0;
      for (let color = 0; color < 2; color++) {
        for (let i = 0; i < L; i++) {
          for (let j = (i + color) & 1; j < L; j += 2) {
            const idx = i * L + j, si = s[idx];
            const dE = 2 * si * this.localField(i, j);
            if (dE <= 0 || this.rng() < ptab[dE]) { s[idx] = -si; acc++; }
          }
        }
      }
      this.sweeps += 1;
      this.accepted += acc;
      return acc;
    }

    // one Wolff single-cluster flip; returns {flipped, mask?, frac}
    wolffStep(wantMask) {
      const L = this.L, N = this.N, s = this.spins, p = this.periodic;
      const pAdd = 1 - Math.exp(-2 / this.T);
      const i0 = (this.rng() * L) | 0, j0 = (this.rng() * L) | 0;
      const s0 = s[i0 * L + j0];
      const mask = wantMask ? new Uint8Array(N) : null;
      const stack = this._stack;
      let top = 0;
      let flipped = 0;
      s[i0 * L + j0] = -s0; if (mask) mask[i0 * L + j0] = 1; flipped++;
      stack[top++] = i0 * L + j0;
      while (top > 0) {
        const idx = stack[--top];
        const i = (idx / L) | 0, j = idx - i * L;
        // four neighbours
        if (i > 0 || p) {
          const ni = i > 0 ? i - 1 : L - 1, nidx = ni * L + j;
          if (s[nidx] === s0 && this.rng() < pAdd) { s[nidx] = -s0; if (mask) mask[nidx] = 1; flipped++; stack[top++] = nidx; }
        }
        if (i + 1 < L || p) {
          const ni = i + 1 < L ? i + 1 : 0, nidx = ni * L + j;
          if (s[nidx] === s0 && this.rng() < pAdd) { s[nidx] = -s0; if (mask) mask[nidx] = 1; flipped++; stack[top++] = nidx; }
        }
        if (j > 0 || p) {
          const nj = j > 0 ? j - 1 : L - 1, nidx = i * L + nj;
          if (s[nidx] === s0 && this.rng() < pAdd) { s[nidx] = -s0; if (mask) mask[nidx] = 1; flipped++; stack[top++] = nidx; }
        }
        if (j + 1 < L || p) {
          const nj = j + 1 < L ? j + 1 : 0, nidx = i * L + nj;
          if (s[nidx] === s0 && this.rng() < pAdd) { s[nidx] = -s0; if (mask) mask[nidx] = 1; flipped++; stack[top++] = nidx; }
        }
      }
      this.cluster_flips += 1;
      this.flipped_sites += flipped;
      return { flipped, mask, frac: flipped / N };
    }

    // one MC unit with the current algorithm
    unit(wantMask) {
      if (this.algorithm === 'metropolis') { this.metropolisSweep(); return { mask: null }; }
      return this.wolffStep(wantMask);
    }
  }

  // ---- exact infinite-lattice references (Onsager, Yang and the exact correlation length)
  function ellipk(m) {
    if (m >= 1) return Infinity;
    let a = 1, b = Math.sqrt(1 - m);
    for (let k = 0; k < 60; k++) {
      const na = 0.5 * (a + b);
      b = Math.sqrt(a * b);
      a = na;
      if (Math.abs(a - b) < 1e-15) break;
    }
    return Math.PI / (2 * a);
  }
  function exactEnergy(T) {
    const K = 1 / T, s2 = Math.sinh(2 * K), c2 = Math.cosh(2 * K);
    const k = 2 * s2 / (c2 * c2);
    const kappa = 2 * Math.pow(Math.tanh(2 * K), 2) - 1;
    const u = -(c2 / s2) * (1 + (2 / Math.PI) * kappa * ellipk(k * k));
    return Number.isFinite(u) ? u : -Math.SQRT2;
  }
  function exactMagnetization(T) {
    if (!(T < TC)) return 0;
    const x = 1 - Math.pow(Math.sinh(2 / T), -4);
    return x > 0 ? Math.abs(x) ** 0.125 : 0;
  }
  function exactXi(T) {
    const K = 1 / T, Ks = -0.5 * Math.log(Math.tanh(K));
    const inv = T > TC ? 2 * (Ks - K) : 4 * (K - Ks);
    return inv > 0 ? 1 / inv : Infinity;
  }

  // integrated autocorrelation time with the Sokal self-consistent window (same as ising/correlation.py)
  function tauInt(x) {
    const n = x.length;
    if (n < 4) return 0.5;
    let mean = 0;
    for (let i = 0; i < n; i++) mean += x[i];
    mean /= n;
    let v = 0;
    for (let i = 0; i < n; i++) { const d = x[i] - mean; v += d * d; }
    v /= n;
    if (v === 0) return 0.5;
    const maxLag = Math.min(n >> 2, 2000);
    const y = new Float64Array(n);
    for (let i = 0; i < n; i++) y[i] = x[i] - mean;
    let tau = 0.5;
    for (let t = 1; t <= maxLag; t++) {
      let c = 0;
      for (let i = 0; i < n - t; i++) c += y[i] * y[i + t];
      tau += c / (n * v);
      if (t >= 6 * tau) break;
    }
    return Math.max(tau, 0.5);
  }

  // accumulators for the sampling phase
  class SamplerStats {
    constructor() { this.reset(); }
    reset() {
      this.n = 0;
      this.e = []; this.m = [];
      this.hist = new Array(81).fill(0);
      this._sumE = 0; this._sumE2 = 0; this._sumM = 0; this._sumMabs = 0; this._sumMabs2 = 0;
      this._cache = null; this._cacheN = -1;
    }
    add(e, m) {
      this.n += 1;
      this.e.push(e); this.m.push(m);
      if (this.e.length > 2000) { this.e.shift(); this.m.shift(); }
      this._sumE += e; this._sumE2 += e * e; this._sumM += m;
      this._sumMabs += Math.abs(m); this._sumMabs2 += m * m;
      const b = Math.min(80, Math.max(0, Math.round((m + 1) / 2 * 80)));
      this.hist[b] += 1;
      this._cache = null;
    }
    summary() {
      if (this.n === 0) return { n: 0 };
      if (this._cache && this._cacheN === this.n) return this._cache;
      const n = this.n;
      const em = this._sumE / n, eVar = Math.max(0, this._sumE2 / n - em * em);
      const mm = this._sumM / n, ma = this._sumMabs / n;
      const maVar = Math.max(0, this._sumMabs2 / n - ma * ma);
      const tauE = tauInt(this.e);
      const tauM = tauInt(this.m.map(Math.abs));
      const out = {
        n, e_mean: em, e_err: Math.sqrt(eVar * 2 * tauE / n),
        m_mean: mm, mabs_mean: ma, mabs_err: Math.sqrt(maVar * 2 * tauM / n),
        m2_mean: this._sumMabs2 / n, tau_int_e: tauE, tau_int_mabs: tauM,
        hist: this.hist.slice(), hist_edges: [-1, 1],
      };
      this._cache = out; this._cacheN = n;
      return out;
    }
  }

  window.IsingLab = { TC, IsingSim, SamplerStats, mulberry32, tauInt, exactEnergy, exactMagnetization, exactXi, ellipk };
})();
