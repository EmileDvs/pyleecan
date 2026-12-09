"""BoreFlower: plot of the bore shape."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyleecan.machine.bore_flower import BoreFlower
from pyleecan.machine.lam_slot import LamSlot


@pytest.mark.parametrize("is_stator", [True, False])
def test_bore_plot(is_stator):
    """The bore is drawn in the color of its lamination, stator or rotor."""
    lam = LamSlot(Rint=0.1, Rext=0.2, is_internal=False, is_stator=is_stator)
    bore = BoreFlower(N=8, Rarc=0.01, alpha=0)
    _, ax = bore.plot(lam=lam)
    color = bore.STATOR_COLOR if is_stator else bore.ROTOR_COLOR
    assert np.allclose(
        ax.patches[0].get_facecolor(), plt.matplotlib.colors.to_rgba(color)
    )


@pytest.mark.parametrize("is_internal", [True, False])
def test_comp_Rmax(is_internal):
    """The tips of the flower arcs are on the bore radius: the maximum radius of the bore (stator or rotor)."""
    lam = LamSlot(
        Rint=0.02, Rext=0.1, is_internal=is_internal, is_stator=not is_internal
    )
    bore = BoreFlower(N=8, Rarc=0.8 * lam.get_Rbo(), alpha=0)
    assert bore.comp_Rmax(lam=lam) == pytest.approx(lam.get_Rbo(), rel=1e-5)
