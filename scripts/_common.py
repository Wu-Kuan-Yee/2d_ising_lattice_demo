"""Shared paths for the scripts.  Also makes the project importable without installation."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DATA = ROOT / "data"
FIGURES = ROOT / "figures"
