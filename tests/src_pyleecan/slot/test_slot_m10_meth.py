import matplotlib.pyplot as plt
import pytest
from numpy import arcsin

from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot.slot import Slot
from pyleecan.slot.slot_m10 import SlotM10

CASES = list()
# Internal Slot
lam = LamSlotMag(is_internal=True, Rext=0.1325)
lam.slot = SlotM10(H1=5e-3, W1=10e-3, H0=5e-3, W0=10e-3, Zs=12)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 5.0629e-5,
        "SA_exp": 5e-5,
        "Ao": 0.078449,
        "H_exp": 5.0943e-3,
        "HA_exp": 5.09437e-3,
        "Rmec": 0.1325,
    }
)

# Outward Slot
lam = LamSlotMag(is_internal=False, Rint=0.1325)
lam.slot = SlotM10(H1=5e-3, W1=10e-3, H0=5e-3, W0=10e-3, Zs=12)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 4.93708e-5,
        "SA_exp": 5e-5,
        "Ao": 0.072745,
        "H_exp": 4.9965e-3,
        "HA_exp": 5.0909e-3,
        "Rmec": 0.1324056630650208,
    }
)

# For AlmostEqual
DELTA = 1e-4


CHECKED = {
    "comp_radius_mec": None,
    "comp_height": DELTA,
    "comp_height_active": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": DELTA,
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared)"""


class Test_Magnet_Type_10_meth:
    """Unittest for MagnetType10 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_angle_opening(self, test_dict):
        """Check that the computation of the average opening angle is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.slot.comp_angle_opening(lam=test_obj)
        assert a == 2 * arcsin(test_obj.slot.W0 / (2 * 0.1325))
        # Check that the analytical method returns the same result as the numerical one
        b = Slot.comp_angle_opening(test_obj.slot, lam=test_obj)
        msg = "Return " + str(a) + " expected " + str(b)
        assert abs((a - b) / a - 0) < DELTA, msg

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_width_opening(self, test_dict):
        """Check that the computation of the average opening width is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.slot.comp_width_opening(lam=test_obj)
        assert a == pytest.approx(test_obj.slot.W0)


def test_schematics_not_cut():
    """The schematics of a slot shows the lamination around the slot (it was cut to the radii of the slot)."""
    slot = SlotM10()
    fig, ax = slot.plot_schematics(is_default=2, type_add_active=5, is_show_fig=False)
    lam = slot.plot_schematics(is_return_default=True, is_default=2)
    Rint, Rext = slot.comp_radius(lam=lam)
    x0, x1 = ax.get_xlim()
    assert x0 < Rint - (Rext - Rint) and x1 > Rext + (Rext - Rint)
    plt.close(fig)
