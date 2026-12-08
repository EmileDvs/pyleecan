import pytest
from numpy import angle

from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w26 import SlotW26

# For AlmostEqual
DELTA = 1e-4

CASES = list()

# Internal Slot
lam = LamSlot(is_internal=True, Rext=0.1)
lam.slot = SlotW26(Zs=12, H0=10e-3, W0=10e-3, H1=0.025, R1=0.01, R2=0.0075)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 7.7471e-4,
        "Ao": 0.10004,
        "Aw": 0.2362668,
        "SO_exp": 0.00010083,
        "SW_exp": 6.7387e-4,
        "H_exp": 5.1285e-2,
    }
)

# External Slot
lam = LamSlot(is_internal=False, Rint=0.1)
lam.slot = SlotW26(Zs=12, H0=10e-3, W0=10e-3, H1=0.025, R1=0.01, R2=0.0075)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 7.73044e-4,
        "Ao": 0.10004,
        "Aw": 0.1254996,
        "SO_exp": 9.9166040e-05,
        "SW_exp": 6.7387e-4,
        "H_exp": 5.103517e-2,
    }
)


CHECKED = {
    "comp_angle_active_eq": None,
    "comp_angle_opening": DELTA,
    "comp_height": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": DELTA,
    "comp_surface_opening": (DELTA, 400),
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared), and its number of points (Ndisc) when given"""


class Test_SlotW26_meth:
    """Pytest for SlotW26 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_schematics(self, test_dict):
        """Check that the schematics is correct."""
        test_obj = test_dict["test_obj"]
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)

        assert angle(point_dict["Z1"]) < 0
        assert angle(point_dict["Z2"]) < 0
        assert angle(point_dict["Z3"]) < 0
        assert angle(point_dict["Z4"]) < 0
        assert angle(point_dict["Z5"]) > 0
        assert angle(point_dict["Z6"]) > 0
        assert angle(point_dict["Z7"]) > 0
        assert angle(point_dict["Z8"]) > 0
        # Check width
        assert abs(point_dict["Z1"] - point_dict["Z8"]) == pytest.approx(
            test_obj.slot.W0
        )
        assert abs(point_dict["Z2"] - point_dict["Z7"]) == pytest.approx(
            test_obj.slot.W0
        )
        assert abs(point_dict["Z4"] - point_dict["Z5"]) == pytest.approx(
            2 * test_obj.slot.R2
        )
        # Check height
        assert abs(point_dict["Z1"] - point_dict["Z2"]) == pytest.approx(
            test_obj.slot.H0
        )
        assert abs(point_dict["Z3"].real - point_dict["Z4"].real) == pytest.approx(
            test_obj.slot.H1
        )
        assert abs(point_dict["Z8"] - point_dict["Z7"]) == pytest.approx(
            test_obj.slot.H0
        )
        assert abs(point_dict["Z6"].real - point_dict["Z5"].real) == pytest.approx(
            test_obj.slot.H1
        )
        assert abs(point_dict["Zc1"] - point_dict["Zc2"]) == pytest.approx(
            test_obj.slot.H1
        )
        # Check radius
        assert abs(point_dict["Z2"] - point_dict["Zc1"]) == pytest.approx(
            test_obj.slot.R1
        )
        assert abs(point_dict["Z3"] - point_dict["Zc1"]) == pytest.approx(
            test_obj.slot.R1
        )
        assert abs(point_dict["Z7"] - point_dict["Zc1"]) == pytest.approx(
            test_obj.slot.R1
        )
        assert abs(point_dict["Z6"] - point_dict["Zc1"]) == pytest.approx(
            test_obj.slot.R1
        )
        assert abs(point_dict["Z4"] - point_dict["Zc2"]) == pytest.approx(
            test_obj.slot.R2
        )
        assert abs(point_dict["Z5"] - point_dict["Zc2"]) == pytest.approx(
            test_obj.slot.R2
        )

    def test_build_geometry_active(self):
        """Check if the build geometry of the winding works correctly."""
        lam = LamSlot(is_internal=True, Rext=0.1325)
        lam.slot = SlotW26(Zs=12, H0=10e-3, W0=10e-3, H1=0, R1=0.01, R2=0.0075)

        result = lam.slot.build_geometry(lam=lam)
        assert len(result) == 5
