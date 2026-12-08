import pytest
from numpy import angle

from pyleecan._core.errors import S25_HWCheckError
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w25 import SlotW25

# For AlmostEqual
DELTA = 1e-4

CASES = list()

# Internal Slot
lam = LamSlot(is_internal=True, Rext=0.1325)
lam.slot = SlotW25(Zs=10, H1=3e-3, H2=30e-3, W3=20e-3, W4=40e-3)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0.001678213,
        "Ao": 0.32527,
        "Aw": 0.45157,
        "SO_exp": 0.0001250086,
        "SW_exp": 0.0015532047,
        "H_exp": 0.032848,
    }
)

# External Slot
lam = LamSlot(is_internal=False, Rint=0.1325)
lam.slot = SlotW25(Zs=10, H1=3e-3, H2=30e-3, W3=20e-3, W4=40e-3)
CASES.append(
    {
        "test_obj": lam,
        "S_exp": 0.00236077388,
        "Ao": 0.32527,
        "Aw": 0.49427,
        "SO_exp": 0.00013062189,
        "SW_exp": 0.00223015199,
        "H_exp": 0.032899,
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


class Test_SlotW25_meth:
    """Pytest for SlotW25 methods."""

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
        # Check height
        assert abs(point_dict["Z1"] - point_dict["Z2"]) == pytest.approx(
            test_obj.slot.H1
        )
        assert abs(point_dict["Z3"] - point_dict["Z4"]) == pytest.approx(
            test_obj.slot.H2
        )
        assert abs(point_dict["Z8"] - point_dict["Z7"]) == pytest.approx(
            test_obj.slot.H1
        )
        assert abs(point_dict["Z6"] - point_dict["Z5"]) == pytest.approx(
            test_obj.slot.H2
        )
        # Radius
        assert abs(point_dict["Z2"]) == pytest.approx(abs(point_dict["Z3"]))
        assert abs(point_dict["Z3"]) == pytest.approx(abs(point_dict["Z6"]))
        assert abs(point_dict["Z6"]) == pytest.approx(abs(point_dict["Z7"]))

    @pytest.mark.parametrize("test_dict", CASES)
    def test_build_geometry_active(self, test_dict):
        """Check that the active geometry is correctly split."""
        test_obj = test_dict["test_obj"]
        surf_list = test_obj.slot.build_geometry_active(Nrad=3, Ntan=2, lam=test_obj)

        # Check label
        assert surf_list[0].label == "Stator_Winding_R0-T0-S0"
        assert surf_list[1].label == "Stator_Winding_R1-T0-S0"
        assert surf_list[2].label == "Stator_Winding_R2-T0-S0"
        assert surf_list[3].label == "Stator_Winding_R0-T1-S0"
        assert surf_list[4].label == "Stator_Winding_R1-T1-S0"
        assert surf_list[5].label == "Stator_Winding_R2-T1-S0"
        # Check tangential position
        assert surf_list[0].point_ref.imag < 0
        assert surf_list[1].point_ref.imag < 0
        assert surf_list[2].point_ref.imag < 0
        assert surf_list[3].point_ref.imag > 0
        assert surf_list[4].point_ref.imag > 0
        assert surf_list[5].point_ref.imag > 0
        # Check radial position
        if test_obj.is_internal:
            # Tan=0
            assert surf_list[0].point_ref.real > surf_list[1].point_ref.real
            assert surf_list[1].point_ref.real > surf_list[2].point_ref.real
            # Tan=1
            assert surf_list[3].point_ref.real > surf_list[4].point_ref.real
            assert surf_list[4].point_ref.real > surf_list[5].point_ref.real
        else:
            # Tan=0
            assert surf_list[0].point_ref.real < surf_list[1].point_ref.real
            assert surf_list[1].point_ref.real < surf_list[2].point_ref.real
            # Tan=1
            assert surf_list[3].point_ref.real < surf_list[4].point_ref.real
            assert surf_list[4].point_ref.real < surf_list[5].point_ref.real

    def test_check_error(self):
        """Check that the check method is correctly raising an error."""
        lam = LamSlot(is_internal=True, Rext=0.1325)
        lam.slot = SlotW25(Zs=100, H1=3e-3, H2=30e-3, W3=20e-3, W4=0.0000000000015)

        with pytest.raises(S25_HWCheckError):
            lam.slot.check(lam=lam)

    def test_get_surface_X(self):
        """Check that the get_surface_X works when stator = false."""
        lam = LamSlot(is_internal=True, Rext=0.1325, is_stator=False)
        lam.slot = SlotW25(Zs=10, H1=3e-3, H2=30e-3, W3=20e-3, W4=40e-3)
        result = lam.slot.get_surface_active(lam=lam)
        assert result.label == "Rotor_Winding_R0-T0-S0"
        assert len(result.get_lines()) == 6
        assert result.is_inside(result.point_ref)

        result = lam.slot.get_surface_opening(lam=lam)
        assert len(result) == 1
        assert result[0].label == "Rotor_SlotOpening_R0-T0-S0"
        assert len(result[0].get_lines()) == 4
        assert result[0].is_inside(result[0].point_ref)

        result = lam.slot.get_surface(lam=lam)
        assert len(result.get_lines()) == 8
        assert result.is_inside(result.point_ref)
