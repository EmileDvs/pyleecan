"""Dimensions of slots and holes which cannot be 0 (NOT_NULL): refused by check(), on their own and on the lamination."""

import re

import pytest

import pyleecan.slot as slot_package
from pyleecan import load_machine
from pyleecan.errors import NullDimensionError, S15FilletError
from pyleecan.machine.lam_hole import LamHole
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.slot import (
    Hole,
    HoleM60,
    HoleM61,
    HoleM62,
    HoleM63,
    SlotM11,
    SlotW23,
    VentilationCirc,
    VentilationPolar,
    VentilationTrap,
)


def heights(cls):
    """Heights of a slot (H0, H1...); none for a hole."""
    if "Zs" not in cls.model_fields:
        return []
    return [name for name in cls.model_fields if re.fullmatch(r"H\d", name)]


NOT_NULL = [
    pytest.param(cls, name, id=f"{cls.__name__}.{name}")
    for cls in (getattr(slot_package, name) for name in slot_package.__all__)
    if isinstance(cls, type)
    for name in getattr(cls, "NOT_NULL", ())
    if heights(cls) != [name]  # Its only height: a slot without height is accepted
]
"""Classes and their dimensions which cannot be 0 (not the only height of a slot)"""

CASES = {
    type(hole): hole
    for hole in (
        HoleM60(W0=0.02, W1=0.003, W2=0.002, W3=0.005, H0=0.02, H1=0.002),
        HoleM61(W0=0.02, W1=0.003, W2=0.002, W3=0.005, H0=0.02, H1=0.005, H2=0.002),
        HoleM62(W0=0.02, H0=0.005, H1=0.002),
        SlotW23(W0=0.002, H0=0.001, H1=0.001, W1=0.004, H2=0.015, W2=0.005),
        HoleM63(W0=0.02, H0=0.005, H1=0.002),
    )
}
"""Holes whose fields have no default"""


def test_not_null_listed():
    """The classes of slots and holes whose geometry fails with a null dimension list it."""
    assert len(NOT_NULL) == 99
    assert slot_package.SlotW10.NOT_NULL == ("W0", "H2")
    # A ventilation of Zh = 0: no duct
    assert "Zh" not in slot_package.VentilationTrap.NOT_NULL


@pytest.mark.parametrize("cls", [VentilationCirc, VentilationPolar, VentilationTrap])
def test_ventilation_without_duct(cls):
    """A ventilation of Zh = 0 has no duct: nothing drawn (was a division by zero)."""
    stator = load_machine("Toyota_Prius").stator
    surfaces = stator.build_geometry()
    stator.axial_vent = [cls(Zh=0)]
    stator.check()
    assert len(stator.build_geometry()) == len(surfaces)


@pytest.mark.parametrize("cls, name", NOT_NULL)
def test_null_dimension_refused(cls, name):
    """The dimension set to 0, the others of NOT_NULL not.

    Refused by check() before the other checks, with its name.
    """
    obj = CASES[cls].model_copy(deep=True) if cls in CASES else cls()
    for other in [*cls.NOT_NULL, *heights(cls)]:
        if getattr(obj, other) == 0:
            setattr(
                obj, other, 1e-3
            )  # Null by default (a slot of null height is accepted)
    setattr(obj, name, 0)
    lam = (
        LamHole(Rint=0.02, Rext=0.1)
        if issubclass(cls, Hole)
        else LamSlotWind(Rint=0.02, Rext=0.1)
    )
    with pytest.raises(
        NullDimensionError, match=rf"{cls.__name__}\.{name} must be greater than 0"
    ):
        obj.check(lam=lam)


def test_slot_without_height():
    """A slot of null heights is no slot (the stator of Slotless_CEFC): accepted."""
    stator = load_machine("Slotless_CEFC").stator
    assert isinstance(stator.slot, SlotM11)
    assert stator.slot.H0 == stator.slot.H1 == 0
    stator.check()

    # The shapes of the notches: a null magnet is no key
    assert SlotM11.NOT_NULL == ()


def test_lamination_checks_its_holes():
    """The check of a lamination with holes checks each hole (no hole of Zh = 0)."""
    rotor = load_machine("Toyota_Prius").rotor
    rotor.check()
    rotor.hole[0].Zh = 0
    with pytest.raises(NullDimensionError, match="HoleM50.Zh"):
        rotor.check()


@pytest.mark.parametrize("H0", [0, 1e-3])
def test_slot_w22_closed(H0):
    """SlotW22 closed (W0 = 0), the winding in two layers side by side, draws (cut at the opening: IndexError)."""
    stator = load_machine("Benchmark").stator
    stator.slot.W0 = 0
    stator.slot.H0 = H0
    stator.check()
    assert len(stator.build_geometry()) == len(
        load_machine("Benchmark").stator.build_geometry()
    )


def test_slot_w11_closed_without_wedge():
    """SlotW11 closed (W0 = 0) without wedge (H1 = 0) draws (its opening line had a null length)."""
    stator = load_machine("Toyota_Prius").stator
    assert stator.slot.H1 == 0
    stator.slot.W0 = 0
    stator.check()
    surfaces = stator.build_geometry()
    assert len(surfaces) == len(load_machine("Toyota_Prius").stator.build_geometry())


@pytest.mark.parametrize("name", ["TESLA_S", "AUDI_eTron"])
def test_slot_w15_opening_in_fillet(name):
    """SlotW15: the corner of the opening inside the fillet R1 is refused (NaN points: a split error or NaN lines)."""
    stator = load_machine(name).stator
    stator.check()
    stator.slot.H1 = 0
    with pytest.raises(S15FilletError, match="inside the fillet R1"):
        stator.slot.check(lam=stator)
