import pytest

from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot.slot_m13 import SlotM13

CASES = list()
# Internal Slot inset
lam = LamSlotMag(Rint=40e-3, Rext=90e-3, is_internal=True)
lam.slot = SlotM13(Zs=8, W0=0.04, H0=0.02, H1=0.02, W1=0.04, Rtopm=0.04)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 8.6016e-4,
        "SA_exp": 7.3057e-4,
        "Ao": 0.448186,
        "H_exp": 0.02225,
        "HA_exp": 0.02,
        "Rmec": 90e-3,
    }
)

# external slot inset
lam = LamSlotMag(Rint=110e-3, Rext=200e-3, is_internal=False)
lam.slot = SlotM13(Zs=4, W0=0.04, H0=0.025, H1=0.02, W1=0.04, Rtopm=0.04)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 9.51025e-4,
        "SA_exp": 7.3057e-4,
        "Ao": 0.36567,
        "H_exp": 0.02466,
        "HA_exp": 0.0214935037,  # Radial extent of the magnet: its flat side is not on a circle
        "Rmec": 110e-3,
    }
)

# Internal slot surface
lam = LamSlotMag(Rint=40e-3, Rext=90e-3, is_internal=True)
lam.slot = SlotM13(Zs=4, W0=0.08, H0=0, H1=0.02, W1=0.08, Rtopm=0.0601)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 5.05584e-4,
        "SA_exp": 1.2166e-3,
        "Ao": 0.9211,
        "H_exp": 0.009377,
        "HA_exp": 0.02,
        "Rmec": 0.100622,
    }
)

# For AlmostEqual
DELTA = 1e-4


CHECKED = {
    "comp_height_active": DELTA,
    "comp_angle_opening": DELTA,
    "comp_height": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": DELTA,
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared)"""


class Test_Magnet_Type_13_meth:
    """Unittest for MagnetType13 methods."""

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
