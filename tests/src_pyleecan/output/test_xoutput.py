"""XOutput: the outputs of a multi-simulation, their plots and memory."""

import matplotlib.pyplot as plt
import pytest

from pyleecan.errors import PlotError
from pyleecan.optimization.opti_objective import OptiObjective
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
    """The values of the keepers against the parameter, labelled with their units; the generations in a scatter."""
    _, ax = xoutput.plot_multi("P", "T", is_show_fig=False)
    assert [line.get_xydata().tolist() for line in ax.get_lines()] == [[[1, 3], [2, 4]]]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("P", "T [N.m]")

    # Colored by a keeper: its symbol in the legend
    _, ax = xoutput.plot_multi("P", "T", c_symbol="T", is_show_fig=False)
    assert [text.get_text() for text in ax.get_legend().get_texts()] == ["T"]

    # Generations: one point per individual, returned axes (None before when it made the figure)
    ax = xoutput.plot_generation("P", "T")
    assert ax.collections[0].get_offsets().tolist() == [[1, 3], [2, 4]]
    assert ax.get_title() == "Fitness values for each individual"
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


def test_plot_compare(xoutput):
    """One curve per XOutput, in a color of its own (more XOutputs than colors: the colors cycle), labelled by their simulation."""
    others = []
    for factor in (2, 3):
        other = xoutput.model_copy(deep=True)
        other.simu.name = f"times {factor}"
        other["T"].result = [factor * value for value in xoutput["T"].result]
        others.append(other)
    xoutput.simu.name = "reference"
    _, ax = xoutput.plot_compare(others, "P", "T", is_show_fig=False)
    assert [line.get_ydata().tolist() for line in ax.get_lines()] == [
        [3, 4],
        [6, 8],
        [9, 12],
    ]
    assert [text.get_text() for text in ax.get_legend().get_texts()] == [
        "reference",
        "times 2",
        "times 3",
    ]
    assert ax.get_xlabel() == "P" and ax.get_ylabel() == "T [N.m]"
    plt.close("all")

    # Labels by name, legends given
    _, ax = xoutput.plot_compare(
        others,
        "P",
        "T",
        is_return_name=True,
        legends=["a", "b", "c"],
        is_show_fig=False,
    )
    assert ax.get_ylabel() == "T [N.m]"  # The name of the keeper is its symbol here
    assert [text.get_text() for text in ax.get_legend().get_texts()] == ["a", "b", "c"]

    # More XOutputs than colors
    many = [xoutput.model_copy(deep=True) for _ in range(len(xoutput.COLORS) + 1)]
    _, ax = xoutput.plot_compare(many, "P", "T", is_show_fig=False)
    colors = [line.get_color() for line in ax.get_lines()]
    assert len(colors) == len(many) + 1 and colors[0] == colors[len(xoutput.COLORS)]
    plt.close("all")


def test_plot_compare_errors(xoutput):
    """An unknown symbol or a wrong number of legends is refused (an unknown symbol plotted another quantity)."""
    with pytest.raises(PlotError, match="no data of symbol 'Q'.*'T'"):
        xoutput.plot_compare([], "P", "Q", is_show_fig=False)
    with pytest.raises(PlotError, match="1 legends for 2 XOutputs"):
        xoutput.plot_compare([xoutput], "P", "T", legends=["a"], is_show_fig=False)
    with pytest.raises(PlotError, match="no data of symbol"):
        xoutput.plot_multi("P", "Q", is_show_fig=False)
    plt.close("all")


def test_get_pareto_index():
    """The valid individuals dominated by no other one, by their index in the output (it failed on the keeper)."""
    xoutput = XOutput(
        xoutput_dict={
            # Two objectives to minimize: individual 1 dominates 0, 2 and 3 are not dominated, 4 is invalid
            "f1": OptiObjective(
                name="f1", symbol="f1", result=[2.0, 1.0, 3.0, 0.5, 0.0]
            ),
            "f2": OptiObjective(
                name="f2", symbol="f2", result=[2.0, 1.0, 0.5, 3.0, 0.0]
            ),
            "is_valid": DataKeeper(
                name="is_valid", symbol="is_valid", result=[1, 1, 1, 1, 0]
            ),
        },
    )
    assert xoutput.get_pareto_index() == [1, 2, 3]
