import pytest

from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot.slot_m12 import SlotM12

CASES = list()
# Internal Slot
lam = LamSlotMag(is_internal=True, Rext=0.1325)
lam.slot = SlotM12(H0=5e-3, W0=10e-3, Zs=12, H1=5e-3, W1=10e-3)
CASES.append(
    {
        "test_obj": lam,
        "Rmec": 0.1325,
        "S_exp": 5.062918e-5,
        "H_exp": 5.094e-3,
        "SA_exp": 4.9685e-5,
        "HA_exp": 5e-3,
        "Ao": 0.075489,
    }
)

# Outward Slot
lam = LamSlotMag(is_internal=False, Rint=0.1325)
lam.slot = SlotM12(H0=5e-3, W0=10e-3, Zs=12, H1=5e-3, W1=10e-3)
CASES.append(
    {
        "test_obj": lam,
        "Rmec": 0.1324056,
        "S_exp": 4.937e-5,
        "H_exp": 4.9965e-3,
        "SA_exp": 5.03147e-5,
        "HA_exp": 5.0909e-3,
        "Ao": 0.075489,
    }
)

# For AlmostEqual
DELTA = 1e-4


CHECKED = {
    "comp_angle_opening": DELTA,
    "comp_height": DELTA,
    "comp_height_active": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": DELTA,
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared)"""


class Test_Magnet_Type_12_meth:
    """Unittest for MagnetType12 methods."""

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

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_point_coordinate(self, test_dict):
        """Check that the point coordinates are correct."""
        test_obj = test_dict["test_obj"]
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)
        Z1 = point_dict["Z1"]
        Z2 = point_dict["Z2"]
        Z3 = point_dict["Z3"]
        Z4 = point_dict["Z4"]
        ZM0 = point_dict["ZM0"]
        ZM1 = point_dict["ZM1"]
        ZM2 = point_dict["ZM2"]
        ZM3 = point_dict["ZM3"]
        ZM4 = point_dict["ZM4"]
        W0 = test_obj.slot.W0
        H0 = test_obj.slot.H0
        W1 = test_obj.slot.W1
        H1 = test_obj.slot.H1

        assert abs(Z1 - Z4) == pytest.approx(W0, rel=DELTA)
        assert abs(Z2 - Z3) == pytest.approx(W0, rel=DELTA)
        assert abs(Z1 - Z2) == pytest.approx(H0, rel=DELTA)
        assert abs(Z3 - Z4) == pytest.approx(H0, rel=DELTA)

        if test_obj.is_internal:
            assert ZM0 == pytest.approx(Z1.real + H1 - H0, rel=DELTA)
        else:
            assert ZM0 == pytest.approx(Z1.real - H1 + H0, rel=DELTA)
        assert abs(ZM1 - ZM4) == pytest.approx(W1, rel=DELTA)
        assert abs(ZM2 - ZM3) == pytest.approx(W1, rel=DELTA)
        assert abs(ZM0 - (Z2 + Z3) / 2) == pytest.approx(H1, rel=DELTA)

        assert abs(ZM2) == pytest.approx(abs(ZM0), rel=DELTA)
        assert abs(ZM3) == pytest.approx(abs(ZM0), rel=DELTA)
