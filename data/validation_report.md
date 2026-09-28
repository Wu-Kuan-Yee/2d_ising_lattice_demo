# Validation report

Generated 2026-09-23 05:45 by `scripts/validate.py`.  All errors are one standard error over independent chains.

## 1. Kernels and exact formulas (pytest)

```
25 passed in 1.20s
```

## 2. Energy and magnetization vs exact results (L = 64, Wolff, 32 chains × 200 samples)

The finite-torus energy is Kaufman's exact partition function for the 64 × 64 periodic lattice; the L = ∞ columns are Onsager's.

| T/Tc | ⟨e⟩ MC | e exact (64² torus) | dev/σ | e exact (L=∞) | ⟨\|m\|⟩ MC | m exact (L=∞) |
|---|---|---|---|---|---|---|
| 1.50 | -0.68470 ± 0.00038 | -0.68496 | +0.7 | -0.68496 | 0.0321 ± 0.0003 | 0.0000 |
| 1.20 | -0.94991 ± 0.00047 | -0.95005 | +0.3 | -0.95005 | 0.0594 ± 0.0006 | 0.0000 |
| 1.10 | -1.10972 ± 0.00040 | -1.10946 | -0.7 | -1.10945 | 0.1011 ± 0.0009 | 0.0000 |
| 1.00 | -1.42396 ± 0.00109 | -1.42394 | -0.0 | -1.41421 | 0.6004 ± 0.0032 | 0.0000 |
| 0.95 | -1.60312 ± 0.00078 | -1.60315 | +0.0 | -1.60315 | 0.8310 ± 0.0006 | 0.8311 |
| 0.90 | -1.71353 ± 0.00041 | -1.71312 | -1.0 | -1.71312 | 0.8962 ± 0.0002 | 0.8959 |
| 0.80 | -1.85247 ± 0.00022 | -1.85243 | -0.1 | -1.85243 | 0.9544 ± 0.0001 | 0.9544 |

Below Tc, ⟨|m|⟩ on a finite lattice is slightly above the infinite-lattice m(T); above Tc it is O(1/L) rather than 0.

## 3. Equilibration check at Tc (L = 512, 60 chains × 100 samples, samples every 2 equivalent sweeps)

| equilibration (equivalent sweeps, from the ordered state) | ⟨e⟩ | e exact (512² torus) | dev/σ |
|---|---|---|---|
| 20 | -1.41535 ± 0.00018 | -1.41543 | +0.4 |
| 50 | -1.41533 ± 0.00019 | -1.41543 | +0.5 |
| 200 | -1.41543 ± 0.00018 | -1.41543 | -0.0 |
| 1000 | -1.41537 ± 0.00019 | -1.41543 | +0.3 |

Wolff from the ordered state equilibrates a 512² lattice at Tc within a few tens of equivalent sweeps; the default of 200 has a wide margin.

## 4. Precomputed G(r) tables (data/correlation)

### 4a. Critical point: power-law exponent η (theory 1/4)

| L | ⟨e⟩ MC | e exact (torus) | dev/σ | fit window | η | chains × samples |
|---|---|---|---|---|---|---|
| 64 | -1.42337 ± 0.00034 | -1.42394 | +1.7 | [4, 8] | 0.2106 ± 0.0012 | 60×400 |
| 64 |  | |  | [8, 16] | 0.1717 ± 0.0017 | 60×400 |
| 64 |  | |  | [4, 16] | 0.1945 ± 0.0014 | 60×400 |
| 128 | -1.41944 ± 0.00018 | -1.41908 | -2.0 | [4, 16] | 0.2196 ± 0.0009 | 60×400 |
| 128 |  | |  | [8, 32] | 0.1893 ± 0.0013 | 60×400 |
| 256 | -1.41647 ± 0.00010 | -1.41664 | +1.8 | [4, 32] | 0.2302 ± 0.0008 | 60×400 |
| 256 |  | |  | [8, 64] | 0.2081 ± 0.0012 | 60×400 |
| 256 |  | |  | [16, 64] | 0.1918 ± 0.0016 | 60×400 |
| 512 | -1.41544 ± 0.00005 | -1.41543 | -0.2 | [4, 64] | 0.2355 ± 0.0007 | 60×400 |
| 512 |  | |  | [8, 128] | 0.2191 ± 0.0012 | 60×400 |
| 512 |  | |  | [32, 128] | 0.1908 ± 0.0018 | 60×400 |
| 1024 | -1.41486 ± 0.00004 | -1.41482 | -1.1 | [4, 128] | 0.2401 ± 0.0007 | 60×200 |
| 1024 |  | |  | [8, 256] | 0.2283 ± 0.0011 | 60×200 |
| 1024 |  | |  | [64, 256] | 0.1935 ± 0.0021 | 60×200 |

On a periodic lattice the effective exponent drifts with the window: periodic images raise G(r) as r → L/2 and the short-distance region carries lattice corrections; the window a ≪ r ≪ L is where η ≈ 1/4 should be read off (section 5 compares G(r) directly with the exact lattice results).

### 4b. High-temperature side: correlation length from an Ornstein–Zernike fit vs exact ξ(T)

| L | T/Tc | fit window | ξ fit | ξ exact (L=∞) | ratio |
|---|---|---|---|---|---|
| 1024 | 1.10 | [6, 36] | 6.248 ± 0.004 | 6.058 | 1.031 |
| 1024 | 1.10 | [12, 48] | 6.127 ± 0.012 | 6.058 | 1.011 |
| 512 | 1.02 | [29, 173] | 29.631 ± 0.158 | 28.754 | 1.030 |
| 512 | 1.02 | [58, 230] | 28.624 ± 0.616 | 28.754 | 0.995 |
| 512 | 1.05 | [12, 70] | 12.092 ± 0.024 | 11.734 | 1.031 |
| 512 | 1.05 | [23, 94] | 11.850 ± 0.073 | 11.734 | 1.010 |
| 512 | 1.10 | [6, 36] | 6.238 ± 0.006 | 6.058 | 1.030 |
| 512 | 1.10 | [12, 48] | 6.109 ± 0.018 | 6.058 | 1.008 |
| 512 | 1.20 | [3, 19] | 3.305 ± 0.002 | 3.217 | 1.028 |
| 512 | 1.20 | [6, 26] | 3.250 ± 0.005 | 3.217 | 1.010 |
| 512 | 1.30 | [2, 14] | 2.318 ± 0.001 | 2.267 | 1.023 |
| 512 | 1.30 | [5, 18] | 2.290 ± 0.003 | 2.267 | 1.010 |
| 512 | 1.50 | [2, 9] | 1.513 ± 0.000 | 1.503 | 1.007 |
| 512 | 1.50 | [3, 12] | 1.504 ± 0.001 | 1.503 | 1.001 |
| 64 | 1.10 | [6, 32] | 6.219 ± 0.062 | 6.058 | 1.027 |
| 64 | 1.10 | [12, 32] | 5.959 ± 0.177 | 6.058 | 0.984 |
| 64 | 1.20 | [3, 19] | 3.291 ± 0.013 | 3.217 | 1.023 |
| 64 | 1.20 | [6, 26] | 3.242 ± 0.035 | 3.217 | 1.008 |
| 64 | 1.50 | [2, 9] | 1.521 ± 0.004 | 1.503 | 1.012 |
| 64 | 1.50 | [3, 12] | 1.523 ± 0.010 | 1.503 | 1.014 |

ξ_exact is the asymptotic decay length; a fit over a finite window with the leading r^(-1/2) e^(-r/ξ) form is a few per cent high at short distance and converges from above as the window moves out.

## 5. Critical two-point function vs exact lattice results (L = 1024, 60 chains × 200 samples)

Raw ⟨s(0) s(x)⟩ on the torus at T = Tc (nothing subtracted), along a lattice axis, x = (n, 0), and along a diagonal, x = (n, n).  Diagonal: exact infinite-lattice values (McCoy–Wu product formula, 2/π, 16/(3π²), …).  Axis: exact 1/√2 at n = 1 (from e(Tc) = −√2), the asymptotic form A n^(−1/4) with A = 0.70338 (Wu, McCoy, Tracy, Barouch) elsewhere; that form carries lattice corrections at the smallest n.

| n | axis MC | axis exact / asymptotic (L=∞) | ratio | diagonal MC | diagonal exact (L=∞) | ratio |
|---|---|---|---|---|---|---|
| 1 | 0.70744 ± 0.00004 | 0.70711 | 1.0005 | 0.63709 ± 0.00006 | 0.63662 | 1.0007 |
| 2 | 0.59532 ± 0.00007 | 0.59147 (asympt.) | 1.0065 | 0.54118 ± 0.00009 | 0.54038 | 1.0015 |
| 3 | 0.53661 ± 0.00009 | 0.53445 (asympt.) | 1.0040 | 0.49033 ± 0.00012 | 0.48927 | 1.0022 |
| 4 | 0.49901 ± 0.00011 | 0.49736 (asympt.) | 1.0033 | 0.45696 ± 0.00014 | 0.45565 | 1.0029 |
| 6 | 0.45100 ± 0.00015 | 0.44942 (asympt.) | 1.0035 | 0.41370 ± 0.00018 | 0.41194 | 1.0043 |
| 8 | 0.42002 ± 0.00018 | 0.41823 (asympt.) | 1.0043 | 0.38560 ± 0.00022 | 0.38343 | 1.0057 |
| 12 | 0.38020 ± 0.00023 | 0.37792 (asympt.) | 1.0061 | 0.34942 ± 0.00028 | 0.34651 | 1.0084 |
| 16 | 0.35447 ± 0.00028 | 0.35169 (asympt.) | 1.0079 | 0.32607 ± 0.00034 | 0.32248 | 1.0111 |
| 24 | 0.32152 ± 0.00035 | 0.31779 (asympt.) | 1.0118 | 0.29620 ± 0.00043 | 0.29140 | 1.0165 |
| 32 | 0.30036 ± 0.00041 | 0.29573 (asympt.) | 1.0156 | 0.27714 ± 0.00051 | 0.27119 | 1.0219 |
| 48 | 0.27348 ± 0.00052 | 0.26723 (asympt.) | 1.0234 | 0.25313 ± 0.00064 | 0.24505 | 1.0330 |
| 64 | 0.25645 ± 0.00061 | 0.24868 (asympt.) | 1.0312 | 0.23802 ± 0.00074 | 0.22804 | 1.0438 |

The diagonal agrees with the exact lattice values at short distance; the ratios then rise linearly in r/L (r = n along the axis, n√2 along the diagonal).  Fitting ratio − 1 = c r/L for 8 ≤ n ≤ 64 gives c = 0.50 along the axis and c = 0.50 along the diagonal: one isotropic correction.  It is the torus: in the operator product σ × σ = 1 + ε + … the energy operator (Δ_ε = 1) has a non-zero expectation value on the periodic L × L lattice, so G_torus/G_plane = 1 + c r/L + O((r/L)²).  The 1/√2 at n = 1 is the same statement as ⟨e⟩ = e_torus in section 2.

