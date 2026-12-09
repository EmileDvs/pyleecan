"""Slots and holes: their analytical methods against the numerical ones of the base class, for every class.

Each class is taken in a lamination where its geometry is valid: from the machines of the library, the cases of the
test modules of the slots, or written here for the classes found in neither. The tolerances are the largest
differences measured on 2026-12-09 with a margin: the numerical methods discretize the lines of the surfaces.
"""

import importlib
from functools import cache
from pathlib import Path

import pytest

import pyleecan.slot as slot_package
from pyleecan import load_machine
from pyleecan._core.io.load import library_files
from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.slot import Slot19, SlotM17, SlotM18_2, SlotW11, VentilationTrap
from pyleecan.slot.hole import Hole
from pyleecan.slot.slot import Slot

CLASSES = [
    cls
    for cls in (getattr(slot_package, name) for name in slot_package.__all__)
    if isinstance(cls, type) and cls not in (Slot, Hole)
]
"""Classes of slots and holes of the package"""

NO_OPENING = {SlotM17}
"""Classes without opening points (a ring of magnet): the numerical methods of Slot do not apply"""

SURFACE_FLOOR = 1e-12
"""Absolute tolerance of the surfaces: a slot without height (H0 = 0) has no surface [m2]"""


def other_cases():
    """Laminations of the classes found neither in the library nor in the test modules (one class each)."""
    stator = LamSlotWind(Rint=0.1, Rext=0.2, is_internal=False, is_stator=True)
    stator.slot = Slot19()
    converted = LamSlotWind(Rint=0.1, Rext=0.2, is_internal=False, is_stator=True)
    converted.slot = SlotW11(
        Zs=36, H0=1e-3, H1=1.5e-3, H2=30e-3, W0=3e-3, W1=8e-3, W2=10e-3, R1=1e-3
    )
    converted.slot = converted.slot.convert_to_SlotUD2(lam=converted)
    ring = LamSlotMag(Rint=0.02, Rext=0.05, is_internal=True, is_stator=False)
    ring.slot = SlotM17(Zs=2)
    magnets = LamSlotMag(Rint=0.02, Rext=0.05, is_internal=True, is_stator=False)
    magnets.slot = SlotM18_2(Zs=8)
    vents = LamSlotWind(Rint=0.02, Rext=0.1, is_internal=True, is_stator=False)
    vents.axial_vent = [VentilationTrap(Zh=6, D0=0.01, H0=0.05, W1=0.01, W2=0.012)]
    return [stator, converted, ring, magnets, vents]


@cache
def instances():
    """Lamination and valid instance of each class of slot or hole, by class."""
    found = {}

    def add(lam):
        for obj in [
            getattr(lam, "slot", None),
            *(getattr(lam, "hole", None) or []),
            *(lam.axial_vent or []),
        ]:
            if obj is not None:
                found.setdefault(type(obj), (lam, obj))

    # Take the cases of the test modules of the slots, then the machines of the library
    for path in sorted(Path(__file__).parent.glob("test_*.py")):
        if path.stem == Path(__file__).stem:
            continue
        module = importlib.import_module(f"tests.src_pyleecan.slot.{path.stem}")
        for value in vars(module).values():
            if isinstance(value, list):
                for case in value:
                    if isinstance(case, dict) and case.get("test_obj") is not None:
                        add(case["test_obj"])
    for name in library_files("machine"):
        for lam in load_machine(name).get_lam_list():
            add(lam)
    for lam in other_cases():
        add(lam)
    return found


def overriding(base, name):
    """Classes of the package derived from base which define their own method name (an analytical one)."""
    return [
        cls
        for cls in CLASSES
        if issubclass(cls, base) and name in cls.__dict__ and cls not in NO_OPENING
    ]


def ids(cls):
    return cls.__name__


def test_every_class_has_an_instance():
    """Every class of slot or hole of the package is checked."""
    assert [cls.__name__ for cls in CLASSES if cls not in instances()] == [
        "HoleMag"
    ]  # Abstract


@pytest.mark.parametrize("cls", overriding(Slot, "comp_angle_opening"), ids=ids)
def test_angle_opening(cls):
    """The angle of the opening of the slot: analytical, and from the points of the opening (Slot)."""
    lam, slot = instances()[cls]
    expected = Slot.comp_angle_opening(slot, lam=lam)
    assert slot.comp_angle_opening(lam=lam) == pytest.approx(
        expected, rel=1e-12, abs=1e-15
    )


@pytest.mark.parametrize("cls", overriding(Slot, "comp_surface"), ids=ids)
def test_surface(cls):
    """The surface of the slot: analytical, and of its discretized lines (Slot); within 1e-4."""
    lam, slot = instances()[cls]
    expected = Slot.comp_surface(slot, lam=lam)
    assert slot.comp_surface(lam=lam) == pytest.approx(
        expected, rel=1e-4, abs=SURFACE_FLOOR
    )


@pytest.mark.parametrize("cls", overriding(Slot, "comp_surface_opening"), ids=ids)
def test_surface_opening(cls):
    """The surface of the opening: analytical, and of its discretized lines (Slot); within 1e-6 of the slot."""
    lam, slot = instances()[cls]
    expected = Slot.comp_surface_opening(slot, Ndisc=400, lam=lam)
    tolerance = 1e-6 * slot.comp_surface(lam=lam) + SURFACE_FLOOR
    assert slot.comp_surface_opening(lam=lam) == pytest.approx(expected, abs=tolerance)


WINDING_SLOTS = [
    pytest.param(
        cls,
        marks=pytest.mark.xfail(
            reason="SlotW62: its opening is the whole outline, the windings inside not cut out (backlog)",
            strict=True,
        ),
        id=cls.__name__,
    )
    if cls.__name__ == "SlotW62"
    else pytest.param(cls, id=cls.__name__)
    for cls in CLASSES
    if issubclass(cls, Slot)
    and hasattr(cls, "get_surface_active")
    and hasattr(cls, "get_surface_opening")
]
"""Slots of a winding (their active surface: the winding)"""


@pytest.mark.parametrize("cls", WINDING_SLOTS)
def test_active_and_opening(cls):
    """The active surfaces and the opening of a winding slot cover the slot (within 1e-5).

    The slots of a pole (W60 to W63) have a winding on each side of the pole: two layers tangentially.
    """
    lam, slot = instances()[cls]
    Ntan = 2 if cls.__name__ in ("SlotW60", "SlotW61", "SlotW62", "SlotW63") else 1
    surfaces = slot.build_geometry_active(
        Nrad=1, Ntan=Ntan, lam=lam
    ) + slot.get_surface_opening(lam=lam)
    expected = slot.get_surface(lam=lam).comp_surface()
    assert sum(surface.comp_surface() for surface in surfaces) == pytest.approx(
        expected, rel=1e-5
    )


@pytest.mark.parametrize("cls", overriding(Hole, "comp_surface"), ids=ids)
def test_hole_surface(cls):
    """The surface of a hole: analytical, and of its discretized lines (Hole); within 1e-4."""
    lam, hole = instances()[cls]
    expected = Hole.comp_surface(hole, lam=lam)
    assert hole.comp_surface(lam=lam) == pytest.approx(
        expected, rel=1e-4, abs=SURFACE_FLOOR
    )


@pytest.mark.parametrize("is_internal", [False, True])
def test_slot19_surface(is_internal):
    """Slot19 opening outwards (stator) or inwards (rotor): the analytical surface as the numerical one.

    The trapezoid between the chords of the two arcs had the height H0, not the distance of the chords (0.5 % too
    small), and the circular segments the signs of an outward slot for both.
    """
    if is_internal:
        lam = LamSlotWind(Rint=0.02, Rext=0.1, is_internal=True, is_stator=False)
    else:
        lam = LamSlotWind(Rint=0.1, Rext=0.2, is_internal=False, is_stator=True)
    lam.slot = Slot19(Zs=12 if is_internal else 36, W0=0.013, H0=0.02, W1=0.01)
    expected = Slot.comp_surface(lam.slot, Ndisc=2000, lam=lam)
    assert lam.slot.comp_surface(lam=lam) == pytest.approx(expected, rel=1e-8)
