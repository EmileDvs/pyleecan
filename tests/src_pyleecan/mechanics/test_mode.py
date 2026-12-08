"""Mode: shape in cartesian coordinates."""

import numpy as np
import pytest

from pyleecan.mechanics.mode import Mode


def test_mode():
    """get_shape_xyz is not implemented."""
    with pytest.raises(NotImplementedError):
        Mode(field=np.zeros((1, 3))).get_shape_xyz()
