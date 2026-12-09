"""SliceModel: slices computed by the magnetic model."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyleecan._core.errors import InputError
from pyleecan.simulation.slice_model import SliceModel


def test_slices_not_set():
    with pytest.raises(InputError, match="The slices are not set"):
        SliceModel().get_data()
    model = SliceModel(
        L=1,
        z_list=[-0.5, 0.5],
        angle_rotor=np.zeros(2),
        angle_stator=np.zeros(2),
        is_step=False,
        is_skew=False,
    )
    assert model.get_data().unique_indices == [0]


def test_plot_slice_model():
    """The skew angle of each slice against its axial position, in degrees (SliceModel.comp_pattern does not exist)."""
    model = SliceModel(z_list=[0, 1], angle_rotor=np.array([0, 0.1]))
    fig, ax = plt.subplots()
    model.plot(fig=fig, ax=ax, is_show_fig=False)
    np.testing.assert_allclose(
        ax.get_lines()[0].get_xydata(), [[0, 0], [1, np.degrees(0.1)]]
    )
    assert ax.get_xlabel() == "Axial direction [m]"
    plt.close("all")
