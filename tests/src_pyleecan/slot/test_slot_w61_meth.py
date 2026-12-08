import pytest

from pyleecan._core.errors import S61_InnerCheckError, S61_WindError, S61_WindWError
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w61 import SlotW61

# For AlmostEqual
DELTA = 1e-5

CASES = list()

# Internal Slot
lam = LamSlot(is_internal=True, Rext=0.1325)
lam.slot = SlotW61(
    Zs=12,
    W0=15e-3,
    W1=40e-3,
    W2=12.5e-3,
    H0=15e-3,
    H1=20e-3,
    H2=25e-3,
    H3=0,
    H4=0,
    W3=0,
)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 1.69308e-3,
        "Aw": 0.29889,
        "SW_exp": 6.875e-4,
        "H_exp": 5.9942749e-2,
        "Ao": 0.41033,
    }
)

# Internal Slot small wind
lam = LamSlot(is_internal=True, Rext=0.1325)
lam.slot = SlotW61(
    Zs=12,
    W0=15e-3,
    W1=40e-3,
    W2=12.5e-3,
    H0=15e-3,
    H1=20e-3,
    H2=25e-3,
    H3=1e-3,
    H4=2e-3,
    W3=3e-3,
)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 1.69308e-3,
        "Aw": 0.2419425,
        "SW_exp": 4.73e-4,
        "H_exp": 5.9942749e-2,
        "Ao": 0.41033,
    }
)


CHECKED = {
    "comp_angle_active_eq": None,
    "comp_angle_opening": DELTA,
    "comp_height": DELTA,
    "comp_surface": DELTA,
    "comp_surface_active": None,
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared)"""


class Test_SlotW61_meth:
    """Pytest for SlotW61 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_build_geometry_active_is_stator_true(self, test_dict):
        """Check that the computation of the average angle is correct."""
        test_obj = test_dict["test_obj"]
        result = test_obj.slot.build_geometry_active(Nrad=1, Ntan=2, lam=test_obj)
        a = result
        assert "Stator_Winding_R0-T0-S0" == a[0].label

    @pytest.mark.parametrize("test_dict", CASES)
    def test_build_geometry_active_error(self, test_dict):
        """Check that the ERROR is raised."""

        test_obj = test_dict["test_obj"]

        with pytest.raises(S61_WindError):
            test_obj.slot.build_geometry_active(Nrad=0, Ntan=0, lam=test_obj)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_check_Inner_error(self, test_dict):
        """Check that the ERROR is raised."""

        test_obj = test_dict["test_obj"].model_copy(deep=True)

        test_obj.is_internal = False
        with pytest.raises(S61_InnerCheckError):
            test_obj.slot.check(lam=test_obj)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_get_surfaces(self, test_dict):
        """Checks that the surfaces are correct."""
        test_obj = test_dict["test_obj"]
        Sact = test_obj.slot.build_geometry_active(Nrad=1, Ntan=2, lam=test_obj)
        Sfull = test_obj.slot.get_surface(lam=test_obj)
        Sop = test_obj.slot.get_surface_opening(lam=test_obj)

        # Sop[0].plot()
        assert len(Sact) == 2
        assert len(Sop) == 1
        S1 = Sact[0].comp_surface() + Sact[1].comp_surface() + Sop[0].comp_surface()
        S2 = Sfull.comp_surface()

        msg = "Act+Op=" + str(S1) + ", Full=" + str(S2)
        assert abs((S1 - S2) / S1) < DELTA, msg

    @pytest.mark.parametrize("test_dict", CASES)
    def test_check_Wind_error(self, test_dict):
        """Check that the ERROR is raised."""

        test_obj = test_dict["test_obj"].model_copy(deep=True)

        test_obj.slot.W3 = 50
        test_obj.is_internal = True
        with pytest.raises(S61_WindWError):
            test_obj.slot.check(lam=test_obj)
