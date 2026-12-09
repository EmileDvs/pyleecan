"""ConvertMC (pyleecan to Motor-CAD and back): bugs found by ty during the switch."""

import importlib
from types import SimpleNamespace

import pytest

from pyleecan import load_machine
from pyleecan._core.errors import CheckTypeError, ConversionError
from pyleecan._core.incomplete import incomplete_object, set_empty
from pyleecan.interfaces.motorcad.convert_mc import ConvertMC
from pyleecan.interfaces.motorcad.rule_complex import RuleComplex
from pyleecan.interfaces.motorcad.rule_simple import RuleSimple
from pyleecan.machine.frame import Frame
from pyleecan.machine.notch_even_dist import NotchEvenDist
from pyleecan.machine.shaft import Shaft
from pyleecan.slot.hole_m62 import HoleM62
from pyleecan.slot.slot_m19 import SlotM19
from pyleecan.slot.slot_w21 import SlotW21
from pyleecan.slot.ventilation_circ import VentilationCirc
from pyleecan.slot.ventilation_polar import VentilationPolar


@pytest.fixture
def converter():
    machine = load_machine("Toyota_Prius")
    return ConvertMC(machine=machine, is_P_to_other=True)


def test_without_machine():
    with pytest.raises(ConversionError, match="The converter has no machine"):
        ConvertMC().convert_hole_to_other()


@pytest.mark.parametrize(
    "duct, name",
    [
        (VentilationCirc(), "Rotor_Circular_Ducts"),
        (VentilationPolar(), "Rotor_Arc_Ducts"),
    ],
)
def test_duct(converter, duct, name):
    converter.machine.rotor.axial_vent = [duct]
    converter.convert_duct_to_other(is_stator=False)
    assert name in converter.other_dict["[Through_Vent]"].values()


@pytest.mark.parametrize(
    "is_rad, name", [(False, "Embedded_Parallel"), (True, "Embedded_Radial")]
)
def test_hole_m62(converter, is_rad, name):
    hole = incomplete_object(HoleM62, W0_is_rad=is_rad)
    converter.machine.rotor.hole = [hole]
    converter.convert_hole_to_other()
    assert name in str(converter.other_dict)


def test_notch(converter):
    notch = NotchEvenDist(notch_shape=SlotM19())
    converter.machine.rotor.notch = [notch]
    converter.select_notch_rules(is_stator=False)
    assert len(converter.rules_list) > 0


def test_winding_layer():
    """The dict of the other rules was lost (None)."""
    rule = RuleComplex(fct_name="winding_layer", folder="MotorCAD")
    other_dict = {"[Dimensions]": {"a": 1}}
    assert rule.convert_to_other(other_dict, None, {}) is other_dict


def test_rule_without_path():
    """The keys and the path of a rule are required."""
    with pytest.raises(CheckTypeError, match="other_key_list, P_obj_path"):
        RuleSimple()


@pytest.mark.parametrize("name", ["SPMSM_015", "SCIM_5kw_Zaheer"])
def test_machine_to_other(name):
    """Whole conversion; the materials are not converted."""
    machine = load_machine(name)
    machine.stator.slot = SlotW21(
        Zs=machine.stator.slot.Zs,
        W0=2e-3,
        W1=3e-3,
        W2=3e-3,
        H0=1e-3,
        H1=0.3,
        H1_is_rad=True,
        H2=20e-3,
    )
    machine.frame, machine.shaft = Frame(), Shaft()
    set_empty(machine.rotor, "notch")  # Older files
    other_dict = ConvertMC().convert_to_other(machine)
    assert other_dict["[Calc_Options]"]["Slot_Type"] == "Parallel_Slot"
    assert other_dict["[Dimensions]"]["Slot_Number"] == machine.stator.slot.Zs


def test_notch_to_P():
    """Notch in a machine without notch."""
    machine = load_machine("SPMSM_015")
    set_empty(machine.rotor, "notch")  # Older files
    converter = ConvertMC(machine=machine, is_P_to_other=False)
    converter.other_dict = {"[Dimensions]": {"PoleNotchDepth": 1}}
    converter.convert_notch_to_P(is_stator=False)
    assert [type(x.notch_shape).__name__ for x in machine.rotor.notch] == ["SlotM19"]


def test_material_path():
    with pytest.raises(ValueError, match="Problem in material path"):
        ConvertMC().convert_material_to_P("machine.stator.notch[0].mat")


def test_shaft_spoke_ducts(converter):
    """Shaft spoke ducts of the rotor (no equivalent in pyleecan): not converted (was a NameError)."""
    converter.other_dict = {
        "[Through_Vent]": {"Rotor_Duct_Type": "Rotor_Shaft_Spoke_Ducts"}
    }
    converter.convert_duct_to_P(is_stator=False)
    assert converter.machine.rotor.axial_vent == []


def test_mot_value_before_section(tmp_path):
    """A value of a .mot file before its first section is named (was a NameError)."""
    path = tmp_path / "machine.mot"
    path.write_text("Stator_Bore=80\n[Units]\nUnits_Length=mm\n")
    with pytest.raises(ValueError, match="before the first section"):
        ConvertMC().convert_other_to_dict(str(path))


@pytest.mark.parametrize(
    "module, key",
    [
        ("arc_duct_polar", "duct_id"),
        ("embedded_breadloaf_holem63", "hole_id"),
        ("embedded_parallel_holem62", "hole_id"),
        ("interior_u_shape_holem61", "hole_id"),
        ("interior_v_web_holem57", "hole_id"),
    ],
)
def test_rule_index_checked(module, key):
    """The index of the duct or hole of a rule is an int (the error was created, not raised: NameError)."""
    rule = SimpleNamespace(param_dict={key: "0"})
    other_to_P = importlib.import_module(
        f"pyleecan.interfaces.motorcad.utils.{module}"
    ).other_to_P
    with pytest.raises(ValueError, match=f"{key} must be an int"):
        other_to_P(rule, None, {}, {})
