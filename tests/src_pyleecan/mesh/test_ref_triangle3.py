"""Area of triangles (RefTriangle3.get_element_area), in the plane and in space."""

import numpy as np
import pytest

from pyleecan.mesh.ref_triangle3 import RefTriangle3


def test_area_plane():
    """Shoelace formula, one element or several."""
    triangle = [[0, 0], [2, 0], [0, 3]]
    np.testing.assert_allclose(RefTriangle3().get_element_area(triangle), [3])
    np.testing.assert_allclose(
        RefTriangle3().get_element_area([triangle, [[0, 0], [1, 0], [1, 1]]]), [3, 0.5]
    )


def test_area_space():
    """Triangle in space (NameError before): half the norm of the cross product of two sides."""
    triangle = np.array([[0, 0, 0], [2, 0, 0], [0, 3, 4]])
    np.testing.assert_allclose(RefTriangle3().get_element_area(triangle), [5])
    with pytest.raises(ValueError, match="2 or 3 values"):
        RefTriangle3().get_element_area(np.zeros((1, 3, 4)))
