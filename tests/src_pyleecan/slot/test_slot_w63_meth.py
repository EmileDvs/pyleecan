import pytest

from pyleecan._core.errors import (
    S63_H0CheckError,
    S63_InnerCheckError,
    S63_W0CheckError,
    S63_WindError,
)
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w63 import SlotW63

# For AlmostEqual
DELTA = 1e-5

CASES = list()


# Internal Slot
lam = LamSlot(
    Rint=0.135,
    Rext=0.3,
    is_internal=True,
    is_stator=False,
)
lam.slot = SlotW63(
    Zs=12,
    H0=30e-3,
    W0=30e-3,
    H1=0.78539,
    W1=80e-3,
    H2=40e-3,
    W2=15e-3,
)

CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0.00699400,
        "Aw": 0.2880486802351,
        "SW_exp": 0.0012,
        "H_exp": 0.09361730554,
        "Ao": 0.256135596778,
    }
)

# H1=0
lam = LamSlot(
    Rint=0.135,
    Rext=0.3,
    is_internal=True,
    is_stator=False,
)
lam.slot = SlotW63(
    Zs=12,
    H0=30e-3,
    W0=30e-3,
    H1=0,
    W1=80e-3,
    H2=40e-3,
    W2=15e-3,
)

CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0.0059996,
        "Aw": 0.325341262,
        "SW_exp": 0.0012,
        "H_exp": 0.0765421,
        "Ao": 0.256135596778,
    }
)

# W2=0
lam = LamSlot(
    Rint=0.135,
    Rext=0.3,
    is_internal=True,
    is_stator=False,
)
lam.slot = SlotW63(
    Zs=12,
    H0=10e-3,
    W0=30e-3,
    H1=0.78539,
    W1=80e-3,
    H2=40e-3,
    W2=0,
)

# H2=0 and W2=0
lam = LamSlot(
    Rint=0.135,
    Rext=0.3,
    is_internal=True,
    is_stator=False,
)
lam.slot = SlotW63(
    Zs=12,
    H0=10e-3,
    W0=30e-3,
    H1=0.78539,
    W1=80e-3,
    H2=0,
    W2=0,
)

CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0.0034841,
        "Aw": 0.360020758,
        "SW_exp": 0.0012,
        "H_exp": 0.03566175,
        "Ao": 0.256135596778,
    }
)


CHECKED = {
    "comp_angle_active_eq": None,
    "comp_angle_opening": DELTA,
    "comp_height": DELTA,
    "comp_surface": DELTA,
}
"""Methods checked against the cases by test_slot_analytical.py: tolerance of the numerical method of Slot (None:
not compared)"""


class Test_SlotW63_meth:
    """Pytest for SlotW63 methods."""

    @pytest.mark.parametrize("test_dict", CASES)
    def test_build_geometry_active_is_stator_true(self, test_dict):
        """Check that the computation of the average angle is correct."""
        test_obj = test_dict["test_obj"]
        result = test_obj.slot.build_geometry_active(Nrad=1, Ntan=2, lam=test_obj)
        a = result
        assert "Rotor_Winding_R0-T0-S0" == a[0].label

    @pytest.mark.parametrize("test_dict", CASES)
    def test_build_geometry_active_error(self, test_dict):
        """Check that the ERROR is raised."""

        test_obj = test_dict["test_obj"]

        with pytest.raises(S63_WindError):
            test_obj.slot.build_geometry_active(Nrad=0, Ntan=0, lam=test_obj)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_check_Inner_error(self, test_dict):
        """Check that the ERROR is raised."""

        test_obj = test_dict["test_obj"].model_copy(deep=True)

        test_obj.is_internal = False
        with pytest.raises(S63_InnerCheckError):
            test_obj.slot.check(lam=test_obj)

    @pytest.mark.parametrize("test_dict", CASES)
    def test_get_surfaces(self, test_dict):
        test_obj = test_dict["test_obj"]
        Sact = test_obj.slot.build_geometry_active(Nrad=1, Ntan=2, lam=test_obj)
        Sfull = test_obj.slot.get_surface(lam=test_obj)
        Sop = test_obj.slot.get_surface_opening(lam=test_obj)
        if len(Sact) == 2:
            assert len(Sop) == 1
            S1 = Sact[0].comp_surface() + Sact[1].comp_surface() + Sop[0].comp_surface()
            S2 = Sfull.comp_surface()
        if len(Sact) == 1:
            assert len(Sop) == 1
            S1 = Sact[0].comp_surface() + Sop[0].comp_surface()
            S2 = Sfull.comp_surface()
        msg = "Act+Op=" + str(S1) + ", Full=" + str(S2)
        assert abs((S1 - S2) / S1) < DELTA, msg

    def test_SlotW63_check_S63_W0CheckError_H1(self):
        """Check if the error S63_W0CheckError is correctly raised in the check method."""
        lam = LamSlot(
            Rint=0.135,
            Rext=0.3,
            is_internal=True,
            is_stator=False,
        )
        lam.slot = SlotW63(
            Zs=12,
            H0=30e-3,
            W0=30e-3,
            H1=0.78539,
            W1=20e-3,
            H2=40e-3,
            W2=15e-3,
        )

        with pytest.raises(S63_W0CheckError):
            lam.slot.check(lam=lam)

    def test_SlotW63_check_S63_H0CheckError(self):
        """Check if the error S63_H0CheckError is correctly raised in the check method."""
        lam = LamSlot(
            Rint=0.135,
            Rext=0.3,
            is_internal=True,
            is_stator=False,
        )
        lam.slot = SlotW63(
            Zs=12,
            H0=0,
            W0=30e-3,
            H1=0.78539,
            W1=70e-3,
            H2=40e-3,
            W2=15e-3,
        )

        with pytest.raises(S63_H0CheckError):
            lam.slot.check(lam=lam)

    def test_SlotW63_check_S63_W0CheckError_null_W0(self):
        """Check if the error S63_H0CheckError is correctly raised in the check method."""
        lam = LamSlot(
            Rint=0.135,
            Rext=0.3,
            is_internal=True,
            is_stator=False,
        )
        lam.slot = SlotW63(
            Zs=12,
            H0=30e-3,
            W0=0,
            H1=0.78539,
            W1=70e-3,
            H2=40e-3,
            W2=15e-3,
        )

        with pytest.raises(S63_W0CheckError):
            lam.slot.check(lam=lam)
