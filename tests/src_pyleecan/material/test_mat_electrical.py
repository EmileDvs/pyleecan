"""MatElectrical: resistivity at a temperature."""

import pytest

from pyleecan.material.mat_electrical import MatElectrical


def test_resistivity_without_alpha():
    """The resistivity at another temperature needs its temperature coefficient."""
    with pytest.raises(
        ValueError, match="Cannot calculate resistivity if alpha is None"
    ):
        MatElectrical(rho=1, alpha=None).get_resistivity(T_op=50)
