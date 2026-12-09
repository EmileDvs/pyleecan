import numpy as np

from pyleecan import load_machine
from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.simulation.input import Input


def test_comp_axes_stator_phase_given():
    """The stator phase axis given is kept (it was passed as the periodicity and ignored)."""
    machine = load_machine("Toyota_Prius")
    label = "phase_" + machine.stator.get_label(machine=machine)
    phase = Data1D(
        name="phase",
        unit="",
        values=np.array(["U1", "V1", "W1"]),
        is_components=True,
    )

    axes_dict = Input().comp_axes(
        axes_list=["phase_S"], machine=machine, axes_dict_in={label: phase}
    )

    assert list(axes_dict[label].get_values()) == ["U1", "V1", "W1"]
