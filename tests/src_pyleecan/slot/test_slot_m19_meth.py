import pytest

from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot.slot_m19 import SlotM19

CASES = list()
# Internal Slot
lam = LamSlotMag(is_internal=True, Rext=0.1325)
lam.slot = SlotM19(W0=10e-3, Zs=4, H0=5e-3, W1=5e-3)
CASES.append(
    {
        "test_obj": lam,
        "Rmec": 0.1325,
        "S_exp": 3.740172221187858e-5,
        "H_exp": 5.0e-3,
        "SA_exp": 3.740172221187858e-5,
        "HA_exp": 5.0000000000000044e-3,
        "Ao": 0.0377385,
    }
)

# Outward Slot
lam = LamSlotMag(is_internal=False, Rint=0.1325)
lam.slot = SlotM19(W0=10e-3, Zs=4, H0=5e-3, W1=5e-3)
CASES.append(
    {
        "test_obj": lam,
        "Rmec": 0.132476,
        "S_exp": 3.7598277788121487e-05,
        "H_exp": 0.005090879058170128,
        "SA_exp": 3.7598277788121487e-05,
        "HA_exp": 0.005090879058170128,
        "Ao": 0.0377385,
    }
)

# For AlmostEqual
DELTA = 1e-4


CHECKED = {
    "comp_angle_opening": DELTA,
    "comp_height": DELTA,
    "comp_height_active": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": (DELTA, 2000),
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared), and its number of points (Ndisc) when given"""


class Test_Magnet_Type_19_meth:
    """Unittest for MagnetType19 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_comp_point_coordinate(self, test_dict):
        """Check that the point coordinates are correct."""
        test_obj = test_dict["test_obj"]
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)
        Z1 = point_dict["Z1"]
        Z2 = point_dict["Z2"]
        Z3 = point_dict["Z3"]
        Z4 = point_dict["Z4"]
        W0 = test_obj.slot.W0
        W1 = test_obj.slot.W1
        H0 = test_obj.slot.H0
        Rbo = test_obj.slot.get_Rbo(lam=test_obj)

        msg = "Return " + str(Rbo - (Z2 + Z3) / 2) + "expected " + str(H0)
        assert abs(Rbo - (Z2 + Z3) / 2) == pytest.approx(H0, rel=DELTA), msg
        assert abs(Z1 - Z4) == pytest.approx(W1, rel=DELTA)
        assert abs(Z2 - Z3) == pytest.approx(W0, rel=DELTA)
