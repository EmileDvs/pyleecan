"""LamHole: the pole pair number of a lamination with holes."""

import pytest

from pyleecan.machine.lam_hole import LamHole


def test_lamination_without_hole():
    """The pole pair number of a lamination without hole is not defined."""
    with pytest.raises(ValueError, match="without hole"):
        LamHole(hole=[]).get_pole_pair_number()
