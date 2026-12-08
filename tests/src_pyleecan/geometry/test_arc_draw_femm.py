"""Arc.draw_FEMM: arcs above 180 deg."""

from unittest import mock

import numpy as np
import pytest

from pyleecan.geometry.arc1 import Arc1


@pytest.mark.parametrize("is_trigo", [True, False])
def test_draw_femm_long_arc(is_trigo):
    """Arc above 180 deg: drawn in two halves, each one selected by its middle."""
    arc = Arc1(
        begin=1,
        end=-1j if is_trigo else 1j,
        radius=-1 if is_trigo else 1,
        is_trigo_direction=is_trigo,
    )
    angle = arc.get_angle()
    if abs(angle) < np.pi:
        arc.radius *= -1
        angle = arc.get_angle()
    assert abs(angle) == pytest.approx(3 * np.pi / 2)

    # Draw in a FEMM mock: the middles of the two halves selected
    femm = mock.Mock()
    arc.draw_FEMM(femm=femm, element_size=0)
    selected = femm.handler.mi_selectarcsegment.call_args_list
    selected = {complex(*call.args) for call in selected}
    expected = [np.exp(1j * angle / 4), np.exp(3j * angle / 4)]
    assert len(selected) == 2
    for Z in expected:
        assert min(abs(Z - point) for point in selected) < 1e-9
