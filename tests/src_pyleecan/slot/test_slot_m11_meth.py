import pytest
from numpy import pi

from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot.slot import Slot
from pyleecan.slot.slot_m11 import SlotM11

CASES = list()
# Internal Slot surface
lam = LamSlotMag(is_internal=True, Rext=0.5)
lam.slot = SlotM11(H1=1, W1=pi / 4, H0=0, W0=pi / 4, Zs=4)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0,
        "SA_exp": 0.78539616,
        "H_exp": 0,
        "HA_exp": 1,
        "Rmec": 1.5,
    }
)

# Internal Slot inset
lam = LamSlotMag(is_internal=True, Rext=0.5)
lam.slot = SlotM11(H1=20e-3, W1=pi / 4, H0=40e-3, W0=pi / 4, Zs=4)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0.015079,
        "SA_exp": 7.3827e-3,
        "H_exp": 40e-3,
        "HA_exp": 20e-3,
        "Rmec": 0.5,
    }
)

# Outward Slot inset
lam = LamSlotMag(is_internal=False, Rint=0.1325)
lam.slot = SlotM11(H1=8e-3, W1=pi / 12, H0=5e-3, W0=pi / 10, Zs=8)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 2.1205e-4,
        "SA_exp": 2.7961e-4,
        "H_exp": 5e-3,
        "HA_exp": 8e-3,
        "Rmec": 0.1295,
    }
)

# For AlmostEqual
DELTA = 1e-4


CHECKED = {
    "comp_height": DELTA,
    "comp_height_active": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": DELTA,
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared)"""


class Test_Magnet_Type_11_meth:
    """Unittest for MagnetType11 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_angle_opening(self, test_dict):
        """Check that the computation of the average opening angle is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.slot.comp_angle_opening(lam=test_obj)
        assert a == pytest.approx(test_obj.slot.W0, rel=DELTA)
        # Check that the analytical method returns the same result as the numerical one
        b = Slot.comp_angle_opening(test_obj.slot, lam=test_obj)
        assert a == pytest.approx(b, rel=DELTA)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_width_opening(self, test_dict):
        """Check that the computation of the average opening width is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.slot.comp_width_opening(lam=test_obj)
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)
        assert a == pytest.approx(abs(point_dict["Z1"] - point_dict["Z4"]), rel=DELTA)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_mec_radius(self, test_dict):
        """Check that the computation of the mechanical radius is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.comp_radius_mec()
        assert a == pytest.approx(test_dict["Rmec"], rel=DELTA)
