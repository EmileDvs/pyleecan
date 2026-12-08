from os.path import join

import pytest
from numpy import linspace, pi

from pyleecan import load_machine
from pyleecan.machine.lam_slot_multi_wind import LamSlotMultiWind
from pyleecan.machine.notch_even_dist import NotchEvenDist
from pyleecan.slot.slot_circ import SlotCirc
from pyleecan.slot.slot_w11 import SlotW11
from pyleecan.slot.slot_w22 import SlotW22


def test_LamSlotMultiWind(tmp_path, is_show_fig=False):
    """Stator of 12 slots of 2 kinds alternated, with notches of 2 kinds on the yoke: its areas, its plot."""
    # Load machine
    SPMSM_001 = load_machine("SPMSM_001")

    # New lamination main dimensions definition
    stator = LamSlotMultiWind(
        Kf1=0.96,
        L1=0.05,
        Nrvd=0,
        Wrvd=0,
        Rint=0.02785,
        Rext=0.05,
        is_internal=False,
        is_stator=True,
        winding=SPMSM_001.stator.winding.model_copy(deep=True),
        mat_type=SPMSM_001.stator.mat_type.model_copy(deep=True),
    )

    # New slots definition
    Slot1 = SPMSM_001.stator.slot.model_copy(deep=True)
    Slot2 = SPMSM_001.stator.slot.model_copy(deep=True)
    Slot2.H0 = 0.002
    Slot2.H2 -= 0.002
    Slot2.W0 -= 0.15
    Slot2.is_bore = False

    # Slots are duplicated to get 6 of each in alternance
    slot_list = list()
    for _ in range(6):
        slot_list.append(SlotW22.from_object(Slot1))
        slot_list.append(SlotW22.from_object(Slot2))

    # Assign slots to stator and set positions
    stator.slot_list = slot_list
    stator.alpha = linspace(0, 360, 12, endpoint=False) * pi / 180 + pi / 12

    # Define rectangular notches
    Slot3 = SlotW11(
        Zs=6,
        W0=0.006,
        H0=0.001,
        H1=0.001,
        W1=0.006,
        H2=0.001,
        W2=0.006,
        R1=0.0004,
        is_bore=False,
    )
    notch_1 = NotchEvenDist(notch_shape=Slot3, alpha=pi / 6)
    Slot4 = SlotCirc(Zs=6, W0=0.0035 * 2, H0=0.0035, is_bore=False)
    notch_2 = NotchEvenDist(notch_shape=Slot4, alpha=2 * pi / 6)
    stator.notch = [notch_1, notch_2]

    # Assign stator to machine
    SPMSM_001.stator = stator

    # Check the areas: the yoke without its slots and notches, as drawn
    surfaces = stator.build_geometry(machine=SPMSM_001)
    labels = [surf.label for surf in surfaces]
    assert labels[0] == "Stator-0_Lamination"
    assert sorted(labels[1:]) == sorted(
        f"Stator-0_Winding_R0-T{tan}-S{slot}" for slot in range(12) for tan in range(2)
    )
    areas = stator.comp_surfaces()
    slots = sum(slot.comp_surface(lam=stator) for slot in stator.slot_list)
    assert areas["Sslot"] == pytest.approx(slots)
    assert areas["Syoke"] == pytest.approx(
        pi * (stator.Rext**2 - stator.Rint**2) - areas["Snotch"]
    )
    assert areas["Slam"] == pytest.approx(areas["Syoke"] - areas["Sslot"])
    assert surfaces[0].comp_surface() == pytest.approx(areas["Slam"], rel=1e-4)

    # Plot the machine
    SPMSM_001.plot(
        is_show_fig=is_show_fig, save_path=join(tmp_path, "test_LamSlotMultiWind.png")
    )
    assert (tmp_path / "test_LamSlotMultiWind.png").is_file()
