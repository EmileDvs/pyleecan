"""NodeMat.get_coord: coordinates of nodes by their indices (contiguous, any order, stored as floats)."""

import numpy as np
import pytest

from pyleecan.mesh.node_mat import NodeMat


def test_contiguous_indices():
    """Indices 0 to n-1, possibly stored as floats: the rows of the coordinates."""
    coordinate = np.arange(10.0).reshape(5, 2)
    node = NodeMat(coordinate=coordinate, indice=np.arange(5.0), nb_node=5)
    np.testing.assert_array_equal(node.get_coord([3, 0, 3]), coordinate[[3, 0, 3]])
    np.testing.assert_array_equal(
        node.get_coord(np.array([[1, 2]])), coordinate[[[1, 2]]]
    )


def test_other_indices():
    """Indices in any order: the rows of the indices asked; an index which is not a node raises an IndexError."""
    coordinate = np.arange(8.0).reshape(4, 2)
    node = NodeMat(coordinate=coordinate, indice=np.array([7, 2, 9, 4]), nb_node=4)
    np.testing.assert_array_equal(node.get_coord([9, 7, 4]), coordinate[[2, 0, 3]])
    with pytest.raises(IndexError):
        node.get_coord([3])
    with pytest.raises(IndexError):
        node.get_coord([10])
