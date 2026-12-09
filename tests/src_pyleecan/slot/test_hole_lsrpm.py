from os.path import join

import matplotlib.pyplot as plt
import pytest
from numpy import pi

from pyleecan.machine.frame import Frame
from pyleecan.machine.lam_hole import LamHole
from pyleecan.machine.lamination import Lamination
from pyleecan.machine.machine_ipmsm import MachineIPMSM
from pyleecan.machine.shaft import Shaft
from pyleecan.slot.hole_m_lsrpm import HoleMLSRPM

"""unittest for Lamination with Hole LSRPM plot"""


@pytest.fixture
def machine():
    """Run at the beginning of every test to setup the machine."""
    plt.close("all")
    test_obj = MachineIPMSM()
    test_obj.rotor = LamHole(
        Rint=14e-3, Rext=50e-3, is_stator=False, is_internal=True, L1=0.95
    )
    test_obj.rotor.hole = list()
    test_obj.rotor.hole.append(
        HoleMLSRPM(
            Zh=8,
            W0=3.88e-3,
            W1=12.6 / 180 * pi,
            W2=0.0007,
            H1=0.0023515058436089,
            R1=0.0003,
            R2=0.019327,
            R3=0.0165,
        )
    )
    test_obj.shaft = Shaft(Drsh=test_obj.rotor.Rint * 2, Lshaft=0.95)
    test_obj.stator = Lamination(
        Rint=50.7e-3, Rext=72.5e-3, is_internal=False, is_stator=True, L1=0.95
    )
    test_obj.frame = Frame(Rint=0.12, Rext=0.12, Lfra=0.95)
    return test_obj


def test_Lam_Hole_LSRPM(machine, tmp_path):
    """Test machine plot hole LSRPM with magnet."""

    machine.rotor.plot(is_show_fig=False, machine=machine)
    fig = plt.gcf()
    fig.savefig(join(tmp_path, "test_Lam_Hole_sLSRPM_2-Rotor.png"))

    assert len(fig.axes[0].patches) == 26


def test_Lam_Hole_LSRPM_no_mag(machine, tmp_path):
    """Test machine plot hole LSRPM without magnet."""
    machine.rotor.hole[0].magnet_0 = None
    machine.rotor.plot(is_show_fig=False, machine=machine)
    fig = plt.gcf()

    assert len(fig.axes[0].patches) == 10
    fig.savefig(join(tmp_path, "test_Lam_Hole_sLSRPM_3-Rotor hole without magnet.png"))


def test_magnet_surface_volume_mass(machine):
    """The magnet: the surface drawn, a volume of its length, a mass of its density; the hole: its 3 surfaces drawn."""
    lam = machine.rotor
    hole = lam.hole[0]
    surfaces = hole.build_geometry(lam=lam)
    assert [surf.label for surf in surfaces] == [
        "Rotor_HoleMag_R0-T0-S0",
        "Rotor_HoleVoid_R0-T0-S0",
        "Rotor_HoleVoid_R0-T1-S0",
    ]

    # Magnet: surface, volume and mass
    S_mag = hole.comp_surface_magnet(lam=lam)
    assert S_mag == pytest.approx(1.63634e-4, rel=1e-5)
    assert S_mag == pytest.approx(surfaces[0].comp_surface())
    V_mag = hole.comp_volume_magnet(lam=lam)
    assert V_mag == pytest.approx(S_mag * hole.magnet_0.Lmag)
    rho = hole.magnet_0.mat_type.struct.rho
    assert hole.comp_mass_magnet(lam=lam) == pytest.approx(V_mag * rho)

    # Hole: the magnet and the two voids
    assert hole.comp_surface(lam=lam) == pytest.approx(
        sum(surf.comp_surface() for surf in surfaces)
    )
