"""HoleMag: the mass of each magnet of a hole."""

import pytest

from pyleecan import load_machine


def test_comp_mass_magnet_id():
    """The mass of a magnet is its volume times its density, and the masses add up to the one of the hole."""
    rotor = load_machine("Toyota_Prius").rotor
    hole = rotor.hole[0]

    # Compute the mass of each magnet from its surface, length and density
    for index, magnet in enumerate(hole.get_magnet_list()):
        volume = hole.comp_surface_magnet_id(index, lam=rotor) * magnet.comp_length(
            lam=rotor
        )
        expected = volume * magnet.mat_type.struct.rho
        assert hole.comp_mass_magnet_id(index, lam=rotor) == pytest.approx(expected)

    # Check the sum against the mass of all the magnets of the hole
    masses = [hole.comp_mass_magnet_id(index, lam=rotor) for index in range(2)]
    assert sum(masses) == pytest.approx(hole.comp_mass_magnets(lam=rotor))


def test_comp_mass_magnet_id_without_magnet():
    """A position without magnet weighs nothing."""
    rotor = load_machine("Toyota_Prius").rotor
    hole = rotor.hole[0].model_copy(update={"magnet_0": None})
    assert hole.comp_mass_magnet_id(0, lam=rotor) == 0
    assert hole.comp_mass_magnet_id(1, lam=rotor) > 0
