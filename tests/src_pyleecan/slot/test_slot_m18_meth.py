import pytest
from numpy import angle, pi

from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot.slot import Slot
from pyleecan.slot.slot_m18 import SlotM18

CASES = list()
# Internal Lamination
lam = LamSlotMag(is_internal=True, Rext=0.5)
lam.slot = SlotM18(H0=0.1, Zs=4)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0,
        "SA_exp": 0.0863937,
        "H_exp": 0,
        "HA_exp": 0.1,
        "Rmec": 0.6,
    }
)

# External Lamination
lam = LamSlotMag(is_internal=False, Rint=0.1325)
lam.slot = SlotM18(H0=2.5e-3, Zs=8)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0,
        "SA_exp": 0.000257708,
        "H_exp": 0,
        "HA_exp": 2.5e-3,
        "Rmec": 0.13,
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


class Test_Magnet_Type_18_meth:
    """Unittest for MagnetType18 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_schematics(self, test_dict):
        """Check that the computation of the surface is correct."""
        test_obj = test_dict["test_obj"]
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)

        assert abs(point_dict["ZM1"] - point_dict["ZM2"]) == pytest.approx(
            test_obj.slot.H0
        )
        assert abs(point_dict["ZM3"] - point_dict["ZM4"]) == pytest.approx(
            test_obj.slot.H0
        )
        alpha = pi / test_obj.slot.Zs
        assert angle(point_dict["Z1"]) == pytest.approx(-alpha)
        assert angle(point_dict["Z2"]) == pytest.approx(alpha)
        assert angle(point_dict["ZM1"]) == pytest.approx(-alpha)
        assert angle(point_dict["ZM2"]) == pytest.approx(-alpha)
        assert angle(point_dict["ZM3"]) == pytest.approx(alpha)
        assert angle(point_dict["ZM4"]) == pytest.approx(alpha)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_angle_opening(self, test_dict):
        """Check that the computation of the average opening angle is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.slot.comp_angle_opening(lam=test_obj)
        assert a == pytest.approx(2 * pi / test_obj.slot.Zs, rel=DELTA)

        # Check that the analytical method returns the same result as the numerical one
        b = Slot.comp_angle_opening(test_obj.slot, lam=test_obj)
        msg = "Return " + str(a) + " expected " + str(b)
        assert a == pytest.approx(b, rel=DELTA), msg

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_width_opening(self, test_dict):
        """Check that the computation of the average opening width is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.slot.comp_width_opening(lam=test_obj)
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)
        assert a == pytest.approx(abs(point_dict["Z1"] - point_dict["Z2"]), rel=DELTA)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_mec_radius(self, test_dict):
        """Check that the computation of the mechanical radius is correct."""
        test_obj = test_dict["test_obj"]
        a = test_obj.comp_radius_mec()
        assert a == pytest.approx(test_dict["Rmec"], rel=DELTA)
