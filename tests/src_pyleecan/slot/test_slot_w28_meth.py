import pytest

from pyleecan._core.errors import (
    S28_R1R1CheckError,
    S28_RboW0CheckError,
    S28_ZsCheckError,
)
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w28 import SlotW28

# For AlmostEqual
DELTA = 1e-4

CASES = list()

# Internal Slot
lam = LamSlot(is_internal=True, Rext=84e-3)
lam.slot = SlotW28(Zs=42, W0=3.5e-3, H0=0.45e-3, R1=3.5e-3, H3=14e-3, W3=5e-3)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 1.1448e-4,
        "Ao": 0.0416696,
        "Aw": 0.107065,
        "SO_exp": 1.617540e-06,
        "SW_exp": 1.12862e-4,
        "H_exp": 2.0189e-2,
    }
)

# External Slot
lam = LamSlot(is_internal=False, Rint=85e-3)
lam.slot = SlotW28(Zs=18, W0=7e-3, R1=10e-3, H0=5e-3, H3=30e-3, W3=5e-3)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 1.8896e-3,
        "Ao": 0.082376,
        "Aw": 0.753692,
        "SO_exp": 3.466355e-05,
        "SW_exp": 1.855e-3,
        "H_exp": 6.2602e-2,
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


class Test_SlotW28_meth:
    """Pytest for SlotW28 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_schematics(self, test_dict):
        """Check that the schematics is correct."""
        test_obj = test_dict["test_obj"]
        point_dict = test_obj.slot._comp_point_coordinate(lam=test_obj)

        # Check width
        assert abs(point_dict["Z1"] - point_dict["Z8"]) == pytest.approx(
            test_obj.slot.W0
        )
        assert abs(point_dict["Z2"] - point_dict["Z7"]) == pytest.approx(
            test_obj.slot.W0
        )
        # Check height
        assert abs(point_dict["Z1"] - point_dict["Z2"]) == pytest.approx(
            test_obj.slot.H0
        )
        assert abs(point_dict["Z3"] - point_dict["Z4"]) == pytest.approx(
            test_obj.slot.H3
        )
        assert abs(point_dict["Z8"] - point_dict["Z7"]) == pytest.approx(
            test_obj.slot.H0
        )
        assert abs(point_dict["Z5"] - point_dict["Z6"]) == pytest.approx(
            test_obj.slot.H3
        )

    def test_check(self):
        """Check that the check function is raising error."""
        lam = LamSlot(is_internal=True, Rext=84e-3)
        lam.slot = SlotW28(Zs=420, W0=3.5e-3, H0=0.45e-3, R1=3.5e-3, H3=14e-3, W3=5e-3)

        with pytest.raises(S28_ZsCheckError):
            lam.slot.check(lam=lam)

        lam = LamSlot(is_internal=True, Rext=84e-3)
        lam.slot = SlotW28(Zs=420, W0=300.5, H0=0.45e-3, R1=3.5e-3, H3=14e-3, W3=5e-3)

        with pytest.raises(S28_RboW0CheckError):
            lam.slot.check(lam=lam)

        # Test with Outwards and the error S28_R1R1CheckError to be sure that it works

        lam = LamSlot(
            is_internal=False, Rext=0.000000000000000000151, Rint=0.00000000000001256
        )
        lam.slot = SlotW28(Zs=1, W0=3.5e-53, H0=0, R1=30000000.5, H3=14e-3, W3=5e-3)

        with pytest.raises(S28_R1R1CheckError):
            lam.slot.check(lam=lam)
