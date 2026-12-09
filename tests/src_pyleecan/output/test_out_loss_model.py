"""OutLossModel: scalar losses and sums of losses."""

import numpy as np
import pytest

from pyleecan.output.out_loss_model import OutLossModel


def test_loss_scalar():
    assert OutLossModel(scalar_value=None).get_loss_scalar(1) is None
    assert OutLossModel(scalar_value=4.0).get_loss_scalar(5) == 4.0
    assert OutLossModel(coeff_dict={"2": 3}).get_loss_scalar(2) == 12
    total = OutLossModel(
        name="a", group="a", loss_density=np.ones((1, 2)), coeff_dict={}
    )
    total = total + OutLossModel(
        name="b", group="b", loss_density=np.ones((1, 2)), coeff_dict={"1": 1}
    )
    assert total.name == "a + b" and total.loss_density.tolist() == [[2, 2]]


def test_loss_without_density():
    """Losses are combined with their densities."""
    with pytest.raises(ValueError, match="a loss density is missing"):
        OutLossModel(name="a", loss_density=np.ones(2)) + OutLossModel(name="b")
    total = OutLossModel(name="a", group="g", loss_density=np.ones(2)) + OutLossModel(
        name="b", group="h", loss_density=np.ones(2)
    )
    assert total.name == "a + b" and total.group == "g + h"
    assert np.array_equal(total.loss_density, 2 * np.ones(2))


def test_loss_scalar_without_felec():
    with pytest.raises(ValueError, match="needs felec"):
        OutLossModel(coeff_dict={"1": 2.0}).get_loss_scalar()


@pytest.mark.parametrize("group_names", [None, ["stator core"]])
def test_plot_mesh_groups(monkeypatch, group_names):
    """The losses of all the mesh without groups (an empty group was plotted)."""
    calls = []

    class MeshSol:
        """Mesh solution recording the calls."""

        def get_group(self, names):
            calls.append(("get_group", names))
            return self

        def plot_contour(self, *args, **kwargs):
            calls.append(("plot_contour", args))

    monkeypatch.setattr(
        OutLossModel, "get_mesh_solution", lambda self, **kwargs: MeshSol()
    )
    OutLossModel(name="a").plot_mesh(group_names, out_loss=None, output=None)

    expected = [] if group_names is None else [("get_group", group_names)]
    assert calls == expected + [("plot_contour", ("freqs=sum",))]
