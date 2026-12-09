"""Plots of a DataND: the options which raised NameError (axis to animate, contributions, flat shading, labels)."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_linspace import DataLinspace
from pyleecan.scidatatool.data_time import DataTime


@pytest.fixture
def field():
    """Field over time and the components of a load (labels with a delimiter)."""
    time = DataLinspace(name="time", unit="s", initial=0, final=1, number=8)
    loadcases = Data1D(
        name="loadcases",
        unit="dimless",
        values=np.array(["a_1", "b_2", "c_3"]),
        is_components=True,
    )
    values = np.arange(24.0).reshape(8, 3)
    yield DataTime(
        name="field", symbol="X", unit="W", axes=[time, loadcases], values=values
    )
    plt.close("all")


def test_animated_axis_missing(field, tmp_path):
    """An axis to animate which the data does not have is named."""
    with pytest.raises(ValueError, match="no axis speed"):
        field.plot_2D_Data_Animated(
            "speed[oneperiod]{rpm}", "", "time", save_path=str(tmp_path / "a.gif")
        )
    with pytest.raises(ValueError, match="no axis speed"):
        field.plot_3D_Data_Animated(
            "speed[oneperiod]{rpm}",
            "",
            "time",
            "loadcases",
            save_path=str(tmp_path / "a.gif"),
        )


def test_contribution_without_overall(field):
    """The contributions are the ones to the overall: its axes required."""
    with pytest.raises(ValueError, match="overall_axes"):
        field.plot_2D_Data(
            "time",
            "loadcases[0]",
            contribution_axis="loadcases[all]",
            is_show_fig=False,
        )


def test_flat_shading_given(field):
    """Flat shading asked (pcolormesh) without a discontinuous axis.

    Given to matplotlib (NameError before), which needs the edges of the cells for it.
    """
    with pytest.raises(TypeError, match="shading='flat'"):
        field.plot_3D_Data(
            "time",
            "loadcases",
            is_shading_flat=True,
            type_plot="pcolormesh",
            is_show_fig=False,
        )


def test_labels_without_delimiter(field):
    """Components of the first axis whose labels have no delimiter (FFT in 2D view)."""
    swapped = DataTime(
        name="field",
        symbol="X",
        unit="W",
        axes=[field.axes[1], field.axes[0]],
        values=field.values.T,
    )
    swapped.plot_3D_Data("loadcases", "freqs", annotation_delim="#", is_show_fig=False)

    # The labels kept whole on the axis (no "#" to split them)
    ax = plt.gcf().axes[0]
    assert [label.get_text() for label in ax.get_xticklabels()] == ["a_1", "b_2", "c_3"]
