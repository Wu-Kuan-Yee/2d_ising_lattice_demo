"""Build the compact JSON data bundles used by the static GitHub Pages demo.

The browser-only demo in ``docs/`` cannot read the ``.npz`` tables shipped in
``data/``, so this script flattens them into two JSON files:

* ``docs/data/correlations.json`` - the precomputed G(r) tables (r, G, error bars,
  metadata and the stored fit) used by the correlation-function scene;
* ``docs/data/configs.json`` - the shipped equilibrium configurations (bit-packed
  and base64-encoded) used by the conformal-map scene.

Run it from the repository root whenever the data files change:

    python scripts/make_static_data.py
"""
from __future__ import annotations

import base64
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "data"


def correlations() -> list[dict]:
    rows = []
    for meta_path in sorted((DATA / "correlation").glob("*.json")):
        meta = json.loads(meta_path.read_text())
        table = np.load(meta_path.with_suffix(".npz"))
        fit_key = next((k for k in meta if k.startswith("fit_")), None)
        fit = meta.get(fit_key) if fit_key else None
        kind = None
        if fit_key:
            kind = "power" if "power" in fit_key else ("exp" if "expon" in fit_key else None)
        rows.append(dict(
            name=meta_path.stem,
            L=int(meta["L"]),
            T=float(meta["T"]),
            T_over_Tc=float(meta["T_over_Tc"]),
            n_chains=int(meta["n_chains"]),
            n_samples_per_chain=int(meta["n_samples_per_chain"]),
            e_mean=float(meta["e_mean"]),
            e_err=float(meta["e_err"]),
            e_exact_infinite=float(meta["e_exact_infinite"]),
            mabs_mean=float(meta["mabs_mean"]),
            mabs_err=float(meta["mabs_err"]),
            xi_exact_infinite=meta.get("xi_exact_infinite"),
            subtract=meta.get("subtract"),
            r=[int(x) for x in table["r"]],
            G=[float(x) for x in table["G"]],
            err=[float(x) for x in table["err"]],
            fit=fit,
            fit_kind=kind,
        ))
    return rows


def configs() -> list[dict]:
    rows = []
    for meta_path in sorted((DATA / "configs").glob("*.json")):
        meta = json.loads(meta_path.read_text())
        spins = np.load(meta_path.with_suffix(".npz"))["spins"]
        bits = np.packbits(spins > 0, axis=None).tobytes()
        rows.append(dict(
            name=meta_path.stem,
            L=int(spins.shape[0]),
            T=float(meta["T"]),
            T_over_Tc=float(meta["T_over_Tc"]),
            seed=meta.get("seed"),
            algorithm=meta.get("algorithm"),
            boundary=meta.get("boundary", "periodic"),
            spins=base64.b64encode(bits).decode("ascii"),
        ))
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    corr = correlations()
    conf = configs()
    (OUT / "correlations.json").write_text(json.dumps(corr, separators=(",", ":")))
    (OUT / "configs.json").write_text(json.dumps(conf, separators=(",", ":")))
    print(f"wrote {len(corr)} correlation tables and {len(conf)} configurations to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
