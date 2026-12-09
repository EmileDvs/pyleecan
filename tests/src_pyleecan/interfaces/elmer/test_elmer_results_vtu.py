"""ElmerResultsVTU: the mesh solution read from a VTU file of Elmer."""

import numpy as np
import pytest

from pyleecan._core.errors import ElmerResultsVTUError
from pyleecan._core.lazy_modules import meshio
from pyleecan.interfaces.elmer.elmer_results_vtu import ElmerResultsVTU


def test_build_meshsolution(tmp_path):
    """The fields asked are read, scalar or vector, the others ignored."""
    # Write a triangle with a scalar, a vector and an ignored field
    path = (tmp_path / "results.vtu").as_posix()
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float)
    temperature = np.array([20.0, 40.0, 60.0])
    flux_density = np.arange(9.0).reshape(3, 3)
    meshio.Mesh(
        points,
        [("triangle", np.array([[0, 1, 2]]))],
        point_data={"T": temperature, "B": flux_density, "other": np.ones(3)},
    ).write(path)

    # Read the scalar and vector fields
    store_dict = {
        "T": {"name": "Temperature", "unit": "degC", "symbol": "T", "norm": 1},
        "B": {"name": "Flux density", "unit": "T", "symbol": "B", "norm": 1},
    }
    meshsol = ElmerResultsVTU(
        file_path=path, store_dict=store_dict
    ).build_meshsolution()
    assert set(meshsol.solution_dict) == {"T", "B"}
    np.testing.assert_array_equal(meshsol.solution_dict["T"].field.values, temperature)
    components = meshsol.solution_dict["B"].field.components
    assert list(components) == ["comp_x", "comp_y", "comp_z"]
    np.testing.assert_array_equal(components["comp_y"].values, flux_density[:, 1])


def test_not_a_vtu_file():
    """Only a VTU file is read."""
    with pytest.raises(ElmerResultsVTUError, match="VTU"):
        ElmerResultsVTU(file_path="results.csv").build_meshsolution()
