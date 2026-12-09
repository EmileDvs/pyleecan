"""Hole: magnetization offset, schematics and plot of the holes with magnets."""

import matplotlib.pyplot as plt
import pytest

from pyleecan._core.incomplete import incomplete_object
from pyleecan.slot.hole_m50 import HoleM50
from pyleecan.slot.hole_m51 import HoleM51
from pyleecan.slot.hole_m52 import HoleM52
from pyleecan.slot.hole_m52r import HoleM52R
from pyleecan.slot.hole_m53 import HoleM53
from pyleecan.slot.hole_m57 import HoleM57
from pyleecan.slot.hole_m58 import HoleM58
from pyleecan.slot.hole_m60 import HoleM60
from pyleecan.slot.hole_m61 import HoleM61
from pyleecan.slot.hole_m62 import HoleM62
from pyleecan.slot.hole_m63 import HoleM63
from pyleecan.slot.hole_m_lsrpm import HoleMLSRPM

HOLES = [
    HoleM50,
    HoleM51,
    HoleM52,
    HoleM52R,
    HoleM53,
    HoleM57,
    HoleM58,
    HoleM60,
    HoleM61,
    HoleM62,
    HoleM63,
    HoleMLSRPM,
]
"""Holes with magnets"""


def default_lam(cls):
    """Lamination of the schematics of a hole, with its default dimensions."""
    hole = incomplete_object(cls)
    _ = plt.figure()
    return hole.plot_schematics(
        is_default=True, is_return_default=True, is_show_fig=False
    )


@pytest.mark.parametrize("cls", HOLES)
def test_magnetization_offset(cls):
    """The offset of a magnet adds to its magnetization angle only."""
    lam = default_lam(cls)
    hole = lam.hole[0]
    before = hole.comp_magnetization_dict(lam=lam)
    hole.magnetization_dict_offset = {"magnet_0": 0.1}
    after = hole.comp_magnetization_dict(lam=lam)
    assert after.pop("magnet_0") == pytest.approx(before.pop("magnet_0") + 0.1)
    assert after == before


@pytest.mark.parametrize("cls", HOLES)
def test_schematics_keep_the_magnets(cls):
    """The schematics of a hole do not remove its magnets."""
    lam = default_lam(cls)
    hole = lam.hole[0]
    assert hole.has_magnet()
    hole.plot_schematics(
        is_default=False,
        is_add_point_label=False,
        is_add_schematics=False,
        is_add_main_line=False,
        type_add_active=0,
        is_show_fig=False,
        lam=lam,
    )
    assert hole.has_magnet()


def test_hole_plot_reference():
    """The reference lines of a hole: one per line of its geometry."""
    lam = default_lam(HoleM50)
    _, ax = lam.hole[0].plot(is_add_ref=True, is_show_fig=False, lam=lam)
    assert len(ax.lines) == len(lam.hole[0].build_geometry(lam=lam))
