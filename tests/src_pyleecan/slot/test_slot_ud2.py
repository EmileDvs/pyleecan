"""SlotUD2: a slot converted to a user-defined one, its active surface split into uneven winding layers."""

import matplotlib.pyplot as plt

from pyleecan._core.io.load import load
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.machine.winding_ud import WindingUD
from pyleecan.material.mat_magnetics import MatMagnetics
from pyleecan.slot.slot_ud2 import SlotUD2
from pyleecan.slot.slot_w11 import SlotW11
from pyleecan.slot.ventilation_circ import VentilationCirc
from tests.data.windings import wind_mat


def test_winding_layers(tmp_path):
    """A SlotW11 converted to SlotUD2, its active surface split in 2 x 2 uneven layers: saved, loaded and drawn.

    Figure 17 of the ICEM 2020 paper of pyleecan (user-defined winding with uneven winding layers).
    """
    rotor = LamSlotWind(
        Rint=0.2, Rext=0.5, is_internal=True, is_stator=False, L1=0.9, Nrvd=2, Wrvd=0.05
    )
    rotor.axial_vent = [VentilationCirc(Zh=6, Alpha0=0, D0=100e-3, H0=0.3)]
    rotor.slot = SlotW11(
        Zs=6, H0=15e-3, W0=60e-3, W1=100e-3, W2=100e-3, H1=20e-3, H2=200e-3, R1=1e-3
    )
    rotor.slot = rotor.slot.convert_to_SlotUD2(lam=rotor)
    assert isinstance(rotor.slot, SlotUD2)

    # Split the active surface in two radial and two tangential layers of uneven sizes
    Top, Bottom = rotor.slot.active_surf.split_line(0, 100, is_join=True)
    Bottom_Left, Bottom_Right = Bottom.split_line(
        0.320 - 100j, 0.320 + 100j, is_join=True
    )
    Top_Left, Top_Right = Top.split_line(0.410 - 100j, 0.410 + 100j, is_join=True)
    rotor.slot.split_active_surf_dict = {
        "Nrad=2, Ntan=2": [Bottom_Right, Bottom_Left, Top_Right, Top_Left]
    }
    rotor.winding = WindingUD(wind_mat=wind_mat, qs=4, p=4, Lewout=60e-3)
    rotor.mat_type.mag = MatMagnetics(Wlam=0.5e-3)

    # Save and load (custom setter of split_active_surf_dict), then draw: 2 rotor + 6 vents + 6 x 4 layers
    rotor.save(tmp_path / "rotor_wind_layer.json")
    rotor = load(tmp_path / "rotor_wind_layer.json")
    plt.close("all")
    rotor.plot(is_show_fig=False, is_clean_plot=True, edgecolor="k")
    assert len(plt.gcf().axes[0].patches) == 32
    plt.close("all")
