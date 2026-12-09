"""Slot: plot of a slot, discretization of its surfaces."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w10 import SlotW10


@pytest.mark.parametrize("is_stator", [True, False])
def test_slot_plot_color(is_stator):
    """The slot is drawn in the color of its lamination, stator or rotor."""
    lam = LamSlot(Rint=0.1, Rext=0.2, is_internal=False, is_stator=is_stator)
    lam.slot = SlotW10(Zs=36)
    _, ax = lam.slot.plot(lam=lam, is_show_fig=False)
    color = SlotW10.STATOR_COLOR if is_stator else SlotW10.ROTOR_COLOR
    assert np.allclose(
        ax.patches[0].get_facecolor(), plt.matplotlib.colors.to_rgba(color)
    )


def test_ndisc_on_every_slot():
    """The heights and surfaces of a slot accept Ndisc (the polygonal ones ignore it)."""
    lam = LamSlot(Rint=0.1, Rext=0.2, is_internal=False)
    lam.slot = SlotW10(Zs=36)
    for name in ("comp_height", "comp_surface", "comp_surface_active"):
        method = getattr(lam.slot, name)
        assert method(Ndisc=400, lam=lam) == method(lam=lam)
