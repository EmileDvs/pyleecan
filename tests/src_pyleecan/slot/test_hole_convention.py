"""Conventions of the holes: their radii, the index of their magnets and of their surfaces in the labels."""

import numpy as np
import pytest
from numpy import pi

from pyleecan import load_machine
from pyleecan.machine.lam_hole import LamHole
from pyleecan.machine.magnet import Magnet
from pyleecan.slot.hole_m51 import HoleM51


def hole_m51(W1, H0, H1, magnets):
    """HoleM51 of 6 poles with the magnets given (magnet_0, magnet_1, magnet_2 present or not)."""
    return HoleM51(
        Zh=6,
        W0=0.016,
        W1=W1,
        W2=0.004,
        W3=0.01,
        W4=0.002,
        W5=0.01,
        W6=0.002,
        W7=0.01,
        H0=H0,
        H1=H1,
        H2=0.0055,
        **{
            f"magnet_{index}": Magnet() if present else None
            for index, present in enumerate(magnets)
        },
    )


@pytest.fixture
def rotor():
    """Rotor of 6 poles with two HoleM51, the outer one without magnet_1."""
    lam = LamHole(
        Rint=45e-3 / 2, Rext=81.5e-3, is_stator=False, is_internal=True, L1=0.9
    )
    lam.hole = [
        hole_m51(pi / 4, 0.02, 0.002, (True, False, True)),
        hole_m51(pi / 6, 0.01096, 0.0015, (True, True, True)),
    ]
    return lam


def test_radius():
    """comp_radius: the smallest and largest radius of the surfaces of the hole (a HoleUD moved inward)."""
    BMW = load_machine("BMW_i3")
    hole = BMW.rotor.hole[0]
    for surf in hole.surf_list:
        surf.translate(-5e-3)
    Rint, Rext = hole.comp_radius(lam=BMW.rotor)
    radii = np.concatenate(
        [np.abs(surf.discretize(200)) for surf in hole.build_geometry(lam=BMW.rotor)]
    )
    assert Rint < Rext < BMW.rotor.Rext
    assert radii.min() == pytest.approx(Rint, rel=1e-6)
    assert radii.max() == pytest.approx(Rext)


def test_magnet_id(rotor):
    """The label of a magnet carries its index, from the clockwise side.

    T2 for magnet_2 without magnet_1; the voids are numbered in order.
    """
    labels = [surf.label for surf in rotor.hole[0].build_geometry(lam=rotor)]
    assert labels == [
        "Rotor_HoleVoid_R0-T0-S0",
        "Rotor_HoleMag_R0-T0-S0",
        "Rotor_HoleVoid_R0-T1-S0",
        "Rotor_HoleMag_R0-T2-S0",
        "Rotor_HoleVoid_R0-T2-S0",
    ]

    # Magnets of the full hole: magnet_0 clockwise, magnet_2 anticlockwise
    surfaces = rotor.hole[1].build_geometry(lam=rotor)
    angles = {
        surf.label: np.angle(surf.point_ref)
        for surf in surfaces
        if "HoleMag" in surf.label
    }
    assert list(angles) == [f"Rotor_HoleMag_R1-T{index}-S0" for index in range(3)]
    assert angles["Rotor_HoleMag_R1-T0-S0"] < 0 < angles["Rotor_HoleMag_R1-T2-S0"]


def test_hole_RTS(rotor):
    """R: the index of the hole in the lamination, T: of the surface in the hole, S: of the pole."""
    labels = [surf.label for surf in rotor.build_geometry() if "Hole" in surf.label]
    assert len(labels) == 6 * (5 + 7)
    for pole in range(6):
        assert f"Rotor_HoleMag_R0-T2-S{pole}" in labels
        assert f"Rotor_HoleVoid_R1-T3-S{pole}" in labels
    assert not any("R2-" in label or "S6" in label for label in labels)
