"""Coarse graining: block spins and crops.

The block-spin rule is the *majority rule*: an L x L configuration is tiled by
b x b blocks and each block is replaced by the sign of the sum of its spins.  With
odd b there are no ties; with even b a tie is broken by an independent random coin
(seeded).  This is a picture of coarse graining, not a computed RG flow.
"""
import numpy as np


def block_spin(spins, b=3, seed=0):
    spins = np.asarray(spins, dtype=np.int8)
    L, M = spins.shape
    Lb, Mb = L // b, M // b
    if Lb == 0 or Mb == 0:
        raise ValueError("lattice too small for this block size")
    blk = spins[: Lb * b, : Mb * b].reshape(Lb, b, Mb, b).sum(axis=(1, 3), dtype=np.int32)
    out = np.sign(blk).astype(np.int8)
    ties = out == 0
    if ties.any():
        rng = np.random.default_rng(seed)
        out[ties] = rng.choice(np.array([-1, 1], dtype=np.int8), size=int(ties.sum()))
    return out


def block_spin_levels(spins, b=3, levels=3, seed=0):
    """Successive majority-rule blockings; returns [original, level1, level2, ...]."""
    out = [np.asarray(spins, dtype=np.int8)]
    for k in range(levels):
        if out[-1].shape[0] // b < 2:
            break
        out.append(block_spin(out[-1], b, seed + k))
    return out


def crop(spins, size, origin=(0, 0)):
    """Sub-square of side ``size`` with top-left corner ``origin`` (no wrap)."""
    i0, j0 = origin
    return np.asarray(spins, dtype=np.int8)[i0 : i0 + size, j0 : j0 + size]
