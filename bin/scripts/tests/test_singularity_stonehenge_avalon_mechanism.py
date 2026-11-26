"""Re-export bộ test đặc tả cơ khí E7 `singularity-stonehenge-avalon` cho `bin/scripts/tests`."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

_TARGET = Path(r"E:\Akunarch\bin\scripts\clockwork\tests\test_singularity_stonehenge_avalon_mechanism.py")
_SPEC = importlib.util.spec_from_file_location("_ssa_mech_spec_test_impl", _TARGET)
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
assert _SPEC.loader is not None
_SPEC.loader.exec_module(_MOD)

SingularityStonehengeAvalonMechanismSpecTest = _MOD.SingularityStonehengeAvalonMechanismSpecTest

if __name__ == "__main__":
    unittest.main()
