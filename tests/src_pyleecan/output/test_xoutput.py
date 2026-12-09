"""XOutput: the outputs of a multi-simulation, their plots and memory."""

import matplotlib.pyplot as plt
import pytest

from pyleecan.output.output import Output
from pyleecan.output.xoutput import XOutput
from pyleecan.simulation.data_keeper import DataKeeper
from pyleecan.simulation.param_explorer_set import ParamExplorerSet
from pyleecan.simulation.simu1 import Simu1


@pytest.fixture
def xoutput():
    return XOutput(
        simu=Simu1(),
        output_list=[Output(), Output()],
        paramexplorer_list=[ParamExplorerSet(name="P", symbol="P", value=[1, 2])],
        xoutput_dict={
            "T": DataKeeper(name="T", symbol="T", unit="N.m", result=[3.0, 4.0]),
            "ngen": DataKeeper(name="ngen", symbol="ngen", result=[0, 1]),
            "is_valid": DataKeeper(name="is_valid", symbol="is_valid", result=[1, 1]),
        },
    )


def test_list(xoutput):
    first, second = xoutput.output_list
    assert xoutput.get_param_simu(1) == [2]
    assert xoutput.pop(0) is first
    assert xoutput.output_list[0] is second and len(xoutput.output_list) == 1


def test_plots(xoutput):
    xoutput.plot_multi("P", "T", is_show_fig=False)
    xoutput.plot_multi("P", "T", c_symbol="T", is_show_fig=False)
    xoutput.plot_generation("P", "T")
    plt.close("all")


def test_plot_pareto_needs_solver(xoutput):
    with pytest.raises(TypeError, match="solver"):
        xoutput.plot_pareto("P", "T")


def test_print_memory(xoutput, capsys):
    """Infinite recursion before in a daughter class."""
    from pyleecan.output.lut_dq import LUTdq

    LUTdq(simu=Simu1()).print_memory()
    assert "Total XOutput size" in capsys.readouterr().out
    xoutput.print_memory(detail_level=4)
    text = capsys.readouterr().out
    assert "elec.N0" not in text and "elec.OP: " in text
    assert "model_" not in text and "__" not in text


def test_failed_simulation_output():
    """A simulation which failed (stop_if_error=False) has no output: the error says so."""
    xoutput = XOutput(output_list=[Output(), None])
    assert xoutput.get_output(0) is xoutput.output_list[0]
    with pytest.raises(ValueError, match="simulation 1 failed"):
        xoutput.get_output(1)
    xoutput.print_memory(detail_level=3, is_print=False)  # Skips the failed one


def test_get_symbol_list(xoutput):
    """The symbols of the values kept, then of the parameters explored."""
    assert xoutput.get_symbol_list() == ["T", "ngen", "is_valid", "P"]
