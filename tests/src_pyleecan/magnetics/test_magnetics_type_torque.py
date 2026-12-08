"""Torque of the magnetic models (``type_torque``).

"MST" the Maxwell stress tensor in the air gap, "model" the torque of the solver (FEMM: weighted stress tensor on the
rotor; the two compared: magnetics/test_mag_femm.py).
"""

import pytest

from pyleecan._core.errors import CheckTypeError
from pyleecan.magnetics import MagElmer, MagFEMM, MagLUTdq


@pytest.mark.parametrize("cls", [MagFEMM, MagElmer, MagLUTdq])
def test_values(cls):
    """Default "MST" for every model; another value refused at construction and on assignment."""
    mag = cls()
    assert mag.type_torque == "MST"
    mag.type_torque = "model"
    with pytest.raises(CheckTypeError):
        mag.type_torque = "energy"
    assert mag.type_torque == "model"
    with pytest.raises(CheckTypeError):
        cls(type_torque="mst")
