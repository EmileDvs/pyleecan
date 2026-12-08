from os.path import join

import matplotlib.pyplot as plt
import pytest
from numpy import pi

from pyleecan import load_machine
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.machine.machine_dfim import MachineDFIM
from pyleecan.machine.notch_even_dist import NotchEvenDist
from pyleecan.machine.shaft import Shaft
from pyleecan.machine.winding_ud import WindingUD
from pyleecan.slot.slot_circ import SlotCirc
from pyleecan.slot.slot_m10 import SlotM10
from pyleecan.slot.slot_w10 import SlotW10
from tests.data.windings import wind_mat


def lam_areas(lam, machine, syms=(1,)):
    """Area of the lamination computed (Slam), and drawn for each symmetry (its surfaces labelled Lamination) [m2]."""
    areas = {"Slam": lam.comp_surfaces()["Slam"]}
    for sym in syms:
        surfaces = lam.build_geometry(sym=sym, machine=machine)
        areas[sym] = sym * sum(
            surf.comp_surface()
            for surf in surfaces
            if surf.label.split("_")[1] == "Lamination"
        )
    return areas


def check_notches(lam, machine, before):
    """The lamination lost the area of its notches, computed and drawn (lam_areas before the notches)."""
    notches = sum(
        notch.notch_shape.comp_surface(lam=lam) * notch.notch_shape.Zs
        for notch in lam.notch
    )
    after = lam_areas(lam, machine, [sym for sym in before if sym != "Slam"])
    for key, area in before.items():
        assert area - after[key] == pytest.approx(
            notches, rel=1e-3 if key == "Slam" else 2e-2
        )


def test_LamHole_notch(tmp_path):
    Toyota_Prius = load_machine("Toyota_Prius")
    before = lam_areas(Toyota_Prius.rotor, Toyota_Prius, syms=(1, 8))
    slot_r = SlotW10(Zs=8, W0=5e-3, W1=5e-3, W2=5e-3, H0=0, H1=0, H2=2.5e-3)
    notch = NotchEvenDist(notch_shape=slot_r, alpha=pi / 8)
    Toyota_Prius.rotor.notch = [notch]
    check_notches(Toyota_Prius.rotor, Toyota_Prius, before)

    Toyota_Prius.plot(is_show_fig=False, save_path=join(tmp_path, "Toyota_notch.png"))
    Toyota_Prius.plot(
        sym=8, is_show_fig=False, save_path=join(tmp_path, "Toyota_notch_sym.png")
    )


def test_LamHole_2_notch(tmp_path, is_show_fig=False):
    Toyota_Prius = load_machine("Toyota_Prius")
    slot1 = SlotM10(H0=0.005, H1=0, W0=0.004, W1=0, Zs=12)
    # alpha=2*pi/Zs == alpha=0
    notch1 = NotchEvenDist(alpha=2 * pi / 12, notch_shape=slot1)
    slot2 = SlotM10(H0=0.007, H1=0, W0=0.004, W1=0, Zs=12)
    # Offset -1 slot pitch
    notch2 = NotchEvenDist(alpha=-2 * pi / 48, notch_shape=slot2)
    Toyota_Prius.stator.notch = [notch1, notch2]
    assert Toyota_Prius.stator.comp_periodicity_spatial()[0] == 4

    Toyota_Prius.stator.plot(
        is_show_fig=is_show_fig,
        save_path=join(tmp_path, "Toyota_2_notch.png"),
        machine=Toyota_Prius,
    )
    Toyota_Prius.stator.plot(
        sym=4,
        is_show_fig=is_show_fig,
        save_path=join(tmp_path, "Toyota_2_notch_sym.png"),
        machine=Toyota_Prius,
    )

    # Check surfaces
    S1 = Toyota_Prius.stator.build_geometry(sym=4, machine=Toyota_Prius)[
        0
    ].comp_surface()
    S2 = Toyota_Prius.stator.comp_surfaces()["Slam"] / 4
    assert S1 == pytest.approx(S2, rel=1e-4)


def test_Lam_evenly_dist(tmp_path):
    """Test machine plot with evenly distributed notches (sym and no sym)."""
    print("\nTest plot Notch")
    plt.close("all")
    test_obj = MachineDFIM()
    test_obj.rotor = LamSlotWind(
        Rint=0.2,
        Rext=0.5,
        is_internal=True,
        is_stator=False,
        L1=0.95,
        Nrvd=1,
        Wrvd=0.05,
    )
    test_obj.rotor.slot = SlotW10(
        Zs=6,
        W0=50e-3,
        W1=90e-3,
        W2=100e-3,
        H0=20e-3,
        H1=35e-3,
        H2=130e-3,
        H1_is_rad=False,
    )
    test_obj.rotor.winding = WindingUD(wind_mat=wind_mat, qs=4, p=4, Lewout=60e-3)
    test_obj.shaft = Shaft(Drsh=test_obj.rotor.Rint * 2, Lshaft=1)

    test_obj.stator = LamSlotWind(
        Rint=0.51,
        Rext=0.8,
        is_internal=False,
        is_stator=True,
        L1=0.95,
        Nrvd=1,
        Wrvd=0.05,
    )
    test_obj.stator.slot = SlotW10(
        Zs=6,
        W0=50e-3,
        W1=80e-3,
        W2=50e-3,
        H0=15e-3,
        H1=25e-3,
        H2=140e-3,
        H1_is_rad=False,
    )
    test_obj.stator.winding = WindingUD(wind_mat=wind_mat, qs=4, p=4, Lewout=60e-3)

    test_obj.frame = None

    # Notches setup
    before = [
        lam_areas(lam, test_obj, syms=(1, 2))
        for lam in (test_obj.rotor, test_obj.stator)
    ]
    slot_r = SlotW10(Zs=6, W0=40e-3, W1=40e-3, W2=40e-3, H0=0, H1=0, H2=25e-3)
    notch = NotchEvenDist(notch_shape=slot_r, alpha=0)
    test_obj.rotor.notch = [notch]

    slot_s = SlotW10(Zs=6, W0=80e-3, W1=80e-3, W2=80e-3, H0=0, H1=0, H2=30e-3)
    notch = NotchEvenDist(notch_shape=slot_s, alpha=0.5 * pi / 6)
    test_obj.stator.notch = [notch]

    # Yoke notches
    slot_r = SlotW10(
        Zs=6, W0=40e-3, W1=40e-3, W2=40e-3, H0=0, H1=0, H2=25e-3, is_bore=False
    )
    notch = NotchEvenDist(notch_shape=slot_r, alpha=0)
    test_obj.rotor.notch.append(notch)

    slot_s = SlotW10(
        Zs=6, W0=80e-3, W1=80e-3, W2=80e-3, H0=0, H1=0, H2=30e-3, is_bore=False
    )
    notch = NotchEvenDist(notch_shape=slot_s, alpha=0.5 * pi / 6)
    test_obj.stator.notch.append(notch)

    # Check the areas, plot and save
    for lam, areas in zip((test_obj.rotor, test_obj.stator), before, strict=True):
        check_notches(lam, test_obj, areas)
    test_obj.plot(
        sym=1, is_show_fig=False, save_path=join(tmp_path, "test_Lam_notch_sym_1.png")
    )

    test_obj.stator.plot(
        sym=2,
        is_show_fig=False,
        save_path=join(tmp_path, "test_Lam_notch_sym_2.png"),
        machine=test_obj,
    )

    test_obj.rotor.notch[0].alpha = 0.5 * pi / 6
    test_obj.rotor.notch[1].alpha = 0.5 * pi / 6
    test_obj.rotor.plot(
        sym=2,
        is_show_fig=False,
        save_path=join(tmp_path, "test_Lam_notch_sym_3.png"),
        machine=test_obj,
    )


def test_notch_prius_etron():
    """Notches of the Toyota Prius (stator, and 4 kinds on the rotor around the d axis) and of the AUDI e-tron."""
    Toyota_Prius = load_machine("Toyota_Prius")
    Audi_eTron = load_machine("AUDI_eTron")

    # Notches of the Toyota Prius
    p = Toyota_Prius.get_pole_pair_number()
    NBs = SlotCirc(Zs=24, W0=0.004, H0=0.001)
    NBq = SlotCirc(Zs=2 * p, W0=0.004, H0=0.001)
    NBdq = SlotCirc(Zs=2 * p, W0=0.006, H0=0.001)
    NBd = SlotCirc(Zs=2 * p, W0=0.008, H0=0.001)
    a0 = 0.25
    areas = [
        lam_areas(lam, Toyota_Prius, syms=(1, 8))
        for lam in (Toyota_Prius.stator, Toyota_Prius.rotor)
    ]
    Toyota_Prius.stator.notch = [NotchEvenDist(alpha=0, notch_shape=NBs)]
    Toyota_Prius.rotor.notch = [
        NotchEvenDist(alpha=0, notch_shape=NBq),
        NotchEvenDist(alpha=0.5 * pi / p + a0, notch_shape=NBdq),
        NotchEvenDist(alpha=0.5 * pi / p - a0, notch_shape=NBdq),
        NotchEvenDist(alpha=0.5 * pi / p, notch_shape=NBd),
    ]
    for lam, area in zip((Toyota_Prius.stator, Toyota_Prius.rotor), areas, strict=True):
        check_notches(lam, Toyota_Prius, area)

    # Notches of the AUDI e-tron (29 on the rotor: no symmetry of the rotor)
    areas = [
        lam_areas(lam, Audi_eTron) for lam in (Audi_eTron.stator, Audi_eTron.rotor)
    ]
    Audi_eTron.stator.notch = [
        NotchEvenDist(alpha=0, notch_shape=SlotCirc(Zs=16, W0=0.001, H0=0.0005))
    ]
    Audi_eTron.rotor.notch = [
        NotchEvenDist(alpha=0, notch_shape=SlotCirc(Zs=29, W0=0.001, H0=0.0005))
    ]
    for lam, area in zip((Audi_eTron.stator, Audi_eTron.rotor), areas, strict=True):
        check_notches(lam, Audi_eTron, area)
    Toyota_Prius.plot(sym=8, is_show_fig=False)
    Audi_eTron.plot(is_show_fig=False)
    plt.close("all")
