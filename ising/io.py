"""Configuration files: <name>.npz (int8 spins + JSON metadata) and a <name>.json sidecar."""
import json
import pathlib
import time

import numpy as np


def _npz_path(path):
    path = pathlib.Path(path)
    if not path.name.endswith(".npz"):
        path = path.parent / (path.name + ".npz")
    return path


def _json_path(npz_path):
    return npz_path.parent / (npz_path.name[:-4] + ".json")


def save_config(path, spins, meta):
    path = _npz_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(meta)
    meta.setdefault("saved_at", time.strftime("%Y-%m-%d %H:%M:%S"))
    meta["format"] = "ising-config-v1"
    np.savez_compressed(path, spins=np.asarray(spins, dtype=np.int8), meta=json.dumps(meta))
    _json_path(path).write_text(json.dumps(meta, indent=2))
    return path


def load_config(path):
    path = _npz_path(path)
    with np.load(path) as f:
        spins = f["spins"].astype(np.int8)
        meta = json.loads(str(f["meta"]))
    return spins, meta


def list_configs(directory):
    directory = pathlib.Path(directory)
    out = []
    for p in sorted(directory.glob("*.npz")):
        jp = _json_path(p)
        try:
            meta = json.loads(jp.read_text()) if jp.exists() else {}
        except json.JSONDecodeError:
            meta = {}
        out.append(dict(name=p.name[:-4], path=str(p), meta=meta))
    return out
