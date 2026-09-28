import numpy as np

from ising.coarse import block_spin, block_spin_levels, crop
from ising.io import list_configs, load_config, save_config


def test_block_spin_majority():
    s = -np.ones((6, 6), dtype=np.int8)
    s[:3, :3] = 1
    s[0, 0] = -1  # 8 of 9 up -> still up
    out = block_spin(s, 3)
    assert out.shape == (2, 2)
    assert out[0, 0] == 1 and out[0, 1] == -1 and out[1, 1] == -1


def test_block_spin_levels_and_crop():
    s = np.ones((27, 27), dtype=np.int8)
    lv = block_spin_levels(s, 3, 3)
    assert [x.shape[0] for x in lv] == [27, 9, 3]
    assert crop(s, 5, (1, 2)).shape == (5, 5)


def test_io_roundtrip(tmp_path):
    s = np.random.default_rng(0).choice(np.array([-1, 1], dtype=np.int8), size=(8, 8))
    meta = {"L": 8, "T": 2.3, "seed": 0}
    p = save_config(tmp_path / "a", s, meta)
    s2, m2 = load_config(p)
    assert np.array_equal(s, s2) and m2["T"] == 2.3 and m2["format"] == "ising-config-v1"
    assert list_configs(tmp_path)[0]["name"] == "a"


def test_io_names_with_dots(tmp_path):
    s = np.ones((4, 4), dtype=np.int8)
    p = save_config(tmp_path / "L4_T1.500Tc_seed1", s, {"T": 1.5})
    assert p.name == "L4_T1.500Tc_seed1.npz"
    assert (tmp_path / "L4_T1.500Tc_seed1.json").exists()
    assert list_configs(tmp_path)[0]["name"] == "L4_T1.500Tc_seed1"
    s2, m = load_config(tmp_path / "L4_T1.500Tc_seed1")
    assert m["T"] == 1.5
