# figures/

Output directory for exported pictures; its contents are not version-controlled.

* `scripts/make_conformal_figures.py` writes the conformal pictures of the shipped samples here
  (raw PNG pairs, row figures, the 2 × 2 non-critical/critical comparison, each with a JSON
  record of the map, the sample metadata and the render geometry).
* The *Export* buttons of the conformal-map scene write here too, with time-stamped names.

To regenerate the standard set:

```bash
python scripts/make_conformal_figures.py --L 1024                     # Möbius map w = 1/(z0 - z), d = 1/2
python scripts/make_conformal_figures.py --L 1024 --critical-name L1024_T1.000Tc_seed1_balanced --suffix _balanced
python scripts/make_conformal_figures.py --L 1024 --map power --a 0.5 --p 2
```
