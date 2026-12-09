"""Machine.check: machines of the library, rules of the laminations, slots, conductors."""

import pytest

from pyleecan import load
from pyleecan._core.io.load import library_files, library_path
from pyleecan.errors import (
    C12_WireDontFit,
    CondCheckError,
    LC_VentYokeOut,
    LSC_OverlappingSlot,
    M1C_RingTooLarge,
    S28_ZsCheckError,
    SCC_WrongPhaseNumber,
    SlotCheckError,
    SLSRPMOutterError,
    SquirrelCageCheckError,
)
from pyleecan.machine import CondType12, LamHole, LamSlot
from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.slot import SlotW28, SlotWLSRPM, VentilationCirc

MACHINES = sorted(library_files("machine"))
REFUSED = {
    # Ring larger than the bore of the stator
    "SCIM_006": M1C_RingTooLarge,
    "SCIM_L2EP_48s_2p": M1C_RingTooLarge,
    # Magnets which touch
    "SPMSM_LamSlotMultiWind": SlotCheckError,
    # Stator winding without conductor (the abstract Conductor, default of Winding): no mass, no resistance
    "LSPM_001": CondCheckError,
    "SCIM_010": CondCheckError,
}


def load_machine(name):
    return load(library_path("machine", name))


@pytest.mark.parametrize("name", sorted(MACHINES))
def test_library(name):
    """Machines of the library: valid, or known to be refused."""
    machine = load_machine(name)
    if name in REFUSED:
        with pytest.raises(REFUSED[name]):
            machine.check()
    else:
        machine.check()


def test_slot_lsrpm():
    """The slot is drawn outwards (the check was inverted)."""
    lam = LamSlot(is_internal=False, Rint=0.0507, Rext=0.0725, slot=SlotWLSRPM())
    lam.slot.check(lam=lam)
    with pytest.raises(SLSRPMOutterError, match="inner lamination"):
        lam = LamSlot(is_internal=True, Rint=0.01, Rext=0.05, slot=SlotWLSRPM())
        lam.slot.check(lam=lam)


def test_slot_wider_than_pitch():
    """A slot wider than the slot pitch is refused (touching slots accepted: SPMSM_001)."""
    # Widen the slot of the stator of the Prius (Zs = 48, pitch 7.5 deg)
    machine = load_machine("Toyota_Prius")
    machine.stator.slot.W1 = 0.1
    with pytest.raises(LSC_OverlappingSlot, match="slot pitch"):
        machine.check()


def test_cage_one_phase_per_bar():
    """A squirrel cage has one phase per bar (LSPM_001 had 14 phases for 28 bars: comp_masses failed)."""
    rotor = load_machine("LSPM_001").rotor
    rotor.check()
    rotor.winding.qs = 14
    with pytest.raises(SCC_WrongPhaseNumber, match="14 for 28 bars"):
        rotor.check()


def test_winding_without_conductor():
    """The abstract Conductor (default of Winding) is refused, its surface named as missing."""
    machine = load_machine("LSPM_001")
    with pytest.raises(CondCheckError, match="conductor of the winding is not defined"):
        machine.check()
    with pytest.raises(CondCheckError, match="set a CondType11"):
        machine.comp_masses()


def test_slot_w28_tolerance():
    """The slots can fill the pitch, 0.1 % of tolerance."""
    lam = load_machine("SCIM_010").stator
    lam.slot.check(lam=lam)
    assert isinstance(lam.slot, SlotW28)
    lam.slot.W3 *= 1.005
    with pytest.raises(S28_ZsCheckError):
        lam.slot.check(lam=lam)


def test_ventilation_between_holes():
    """Between the radius of a lamination with holes, in the yoke of the others."""
    machine = load_machine("Jaguar_I_Pace")
    rotor = machine.rotor
    assert isinstance(rotor, LamHole)
    rotor.check()
    out = VentilationCirc(Zh=8, D0=10e-3, H0=rotor.Rext)
    rotor.axial_vent = [out]
    with pytest.raises(LC_VentYokeOut):
        rotor.check()

    rotor = load_machine("SCIM_5kw_Zaheer").rotor  # Slots
    Ryoke = rotor.Rint + rotor.comp_height_yoke()
    rotor.axial_vent = [VentilationCirc(Zh=8, D0=1e-3, H0=Ryoke)]
    with pytest.raises(LC_VentYokeOut):
        rotor.check()


def test_cond_type12():
    """Diameter not given: nothing to check; same diameter as the wire: valid."""
    CondType12(Nwppc=7, Wwire=2e-4, Wins_wire=None, Wins_cond=None).check()
    CondType12(Nwppc=1, Wwire=1.1035756e-3, Wins_wire=1e-6, Wins_cond=None).check()
    CondType12(Nwppc=1, Wwire=1e-3, Wins_wire=1e-6, Wins_cond=1.002e-3).check()
    with pytest.raises(C12_WireDontFit):
        CondType12(Nwppc=1, Wwire=1e-3, Wins_wire=1e-6, Wins_cond=1.001e-3).check()
    with pytest.raises(C12_WireDontFit):
        CondType12(Nwppc=7, Wwire=1e-3, Wins_wire=0, Wins_cond=1e-3).check()


def test_lam_squirrel_cage_mag():
    """One hole is enough (was an assertion)."""
    rotor = load_machine("LSPM_001").rotor
    assert len(rotor.hole) == 1
    rotor.check()
    rotor.hole[0].Zh += 2
    with pytest.raises(SquirrelCageCheckError, match="same value for p"):
        rotor.check()
    rotor.hole = []
    with pytest.raises(SquirrelCageCheckError, match="must have a hole"):
        rotor.check()


@pytest.mark.parametrize(
    "name",
    [
        "Toyota_Prius",  # IPMSM
        "SPMSM_001",
        "Railway_Traction",
        "Renault_Zoe",  # WRSM
        "SynRM_001",
        "AUDI_eTron",  # CondType22 bars
    ],
)
def test_check_without_shaft(name):
    """A machine without shaft is valid (the shaft was needed)."""
    obj = load_machine(name)
    obj.shaft = None
    obj.check()


def test_check_of_daughter_class():
    """A class derived from a lamination checks it (infinite recursion before)."""

    class MyLam(LamSlotMag):
        pass

    obj = load_machine("SPMSM_001")
    MyLam.from_object(obj.rotor).check()
