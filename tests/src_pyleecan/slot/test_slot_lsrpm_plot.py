from os.path import join

import matplotlib.pyplot as plt
import pytest
from numpy import array, zeros

from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.machine.winding_ud import WindingUD
from pyleecan.slot.slot import Slot
from pyleecan.slot.slot_w_lsrpm import SlotWLSRPM

"""unittest for Lamination with winding plot"""


@pytest.fixture
def machine():
    """Run at the begining of every test to setup the machine."""
    plt.close("all")
    test_obj = LamSlotWind(
        Rint=50.7e-3,
        Rext=72.5e-3,
        is_internal=False,
        is_stator=True,
        L1=0.95,
        Nrvd=0,
        Wrvd=0,
    )
    test_obj.slot = SlotWLSRPM(
        Zs=12, W1=8e-3, W3=11.6e-3, H2=14.8e-3, R1=0.75e-3, H3=2e-3
    )

    return test_obj


# wind_mat = zeros((2, 2, 6, 4))  # Nrad, Ntan, Zs, qs
# wind_mat[0, 0, :, :] = array(
#     [[1, 0, 1, 0, 0, 0], [0, 0, 0, 0, 0, 0], [0, 0, 0, -1, -1, 0], [0, -1, 0, 0, 0, 1]]
# ).T

# wind_mat[1, 0, :, :] = array(
#     [[0, 0, 0, 0, 0, 0], [-1, 0, -1, 0, 0, -1], [0, 0, 0, 0, 1, 0], [0, 1, 0, 1, 0, 0]]
# ).T

# wind_mat[0, 1, :, :] = array(
#     [[-1, 0, 0, 0, 1, 0], [0, 0, 0, 1, 0, 0], [0, 1, 0, 0, 0, 0], [0, 0, -1, 0, 0, -1]]
# ).T

# wind_mat[1, 1, :, :] = array(
#     [[0, 0, 0, -1, -1, 0], [1, 0, 0, 0, 0, 1], [0, -1, 1, 0, 0, 0], [0, 0, 0, 0, 0, 0]]
# ).T
###
wind_mat_LSRPM = zeros((2, 2, 12, 6))  # Nrad, Ntan, Zs, qs
wind_mat_LSRPM[0, 0, :, :] = array(
    [
        [-1, 0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0],
        [0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1, 0],
        [0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ]
).T

wind_mat_LSRPM[1, 0, :, :] = array(
    [
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [-1, 0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0],
        [0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1, 0],
        [0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1],
    ]
).T

wind_mat_LSRPM[0, 1, :, :] = array(
    [
        [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1],
        [1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0],
        [0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ]
).T

wind_mat_LSRPM[1, 1, :, :] = array(
    [
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1],
        [1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0],
        [0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0],
    ]
).T


def test_Lam_Wind_LSRPM_wind_tan(machine, tmp_path):
    """Lamination of SlotWLSRPM with a winding of 2 layers and 2 columns: 4 surfaces of winding per slot."""
    machine.winding = WindingUD(wind_mat=wind_mat_LSRPM, qs=6, p=4, Lewout=0)
    surfaces = machine.build_geometry()
    assert sum("_Winding_" in surf.label for surf in surfaces) == 4 * machine.slot.Zs
    machine.plot(is_show_fig=False)
    fig = plt.gcf()
    fig.savefig(join(tmp_path, "test_Lam_Wind_sLSRPM_2-tan-wind.png"))
    assert (tmp_path / "test_Lam_Wind_sLSRPM_2-tan-wind.png").is_file()


def test_slot_dimensions(machine):
    """Analytical opening and heights of SlotWLSRPM, equal to the numerical methods of Slot (its bottom flat: the
    numerical height also counts the bore arc).
    """
    slot = machine.slot
    assert slot.comp_angle_opening(lam=machine) == pytest.approx(
        Slot.comp_angle_opening(slot, lam=machine)
    )
    assert slot.comp_height_damper() == slot.H3
    assert slot.comp_height_wind() == pytest.approx(slot.H2 - slot.H3)
    assert slot.comp_height(lam=machine) == slot.H2
    assert Slot.comp_height(slot, lam=machine) == pytest.approx(slot.H2, rel=1e-2)
