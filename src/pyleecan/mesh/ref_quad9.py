from __future__ import annotations

from typing import ClassVar

import numpy as np

from pyleecan.mesh.ref_element import RefElement
from pyleecan.mesh.utils.lagrange import lagrange_tensor


class RefQuad9(RefElement):
    """Store biquadratic quadrangle elements (9 nodes) for 2D mesh.

    Reference element [-1, 1] x [-1, 1]: the corners counterclockwise from (-1, -1), the middles of the sides (from
    the side of the first two corners), the center (order of VTK, biquadratic quad, and gmsh).
    """

    NODES: ClassVar[np.ndarray] = np.array(
        [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, -1], [1, 0], [0, 1], [-1, 0], [0, 0]],
        dtype=float,
    )
    """Reference coordinates of the nodes"""
    GAUSS_POINTS: ClassVar[np.ndarray | None] = np.array(
        [[x, y] for x in (-1, 0, 1) for y in (-1, 0, 1)], dtype=float
    ) * np.sqrt(3 / 5)
    """Reference coordinates of the quadrature points (3 x 3 Gauss-Legendre)"""
    GAUSS_WEIGHTS: ClassVar[np.ndarray | None] = (
        np.array([wx * wy for wx in (5, 8, 5) for wy in (5, 8, 5)], dtype=float) / 81
    )
    """Weights of the quadrature points"""

    def grad_shape_function(self, point: np.ndarray) -> np.ndarray:
        """Return the gradient of the shape functions at a point of the reference element.

        Parameters
        ----------
        point : ndarray
            reference coordinates (xi, eta)

        Returns
        -------
        gradient : ndarray
            derivatives along xi, then eta (2, 9)
        """
        return lagrange_tensor(self.NODES, point)[1]

    def shape_function(self, points: np.ndarray) -> tuple[np.ndarray, int]:
        """Return the values of the shape functions at points of the reference element.

        Parameters
        ----------
        points : ndarray
            reference coordinates (Npoint, 2), or of one point

        Returns
        -------
        values : ndarray
            values of the shape functions (Npoint, 1, 9)
        nb_shape_func : int
            number of shape functions
        """
        points = np.asarray(points, dtype=float).reshape(-1, 2)
        values = np.array([lagrange_tensor(self.NODES, point)[0] for point in points])
        return values[:, np.newaxis, :], len(self.NODES)

    def _ref_outside(self, point_ref: np.ndarray) -> float:
        """Return how far a reference point is out of the reference square (0 inside)."""
        return max(abs(point_ref[0]) - 1, abs(point_ref[1]) - 1, 0)
