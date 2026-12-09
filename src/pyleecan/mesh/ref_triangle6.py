from __future__ import annotations

from typing import ClassVar

import numpy as np

from pyleecan.mesh.ref_element import RefElement


class RefTriangle6(RefElement):
    """Store quadratic triangle elements (6 nodes) for 2D mesh.

    Reference triangle (0, 0), (1, 0), (0, 1): the corners, then the middles of the sides 0-1, 1-2, 2-0 (order of VTK
    and gmsh).
    """

    NODES: ClassVar[np.ndarray] = np.array(
        [[0, 0], [1, 0], [0, 1], [0.5, 0], [0.5, 0.5], [0, 0.5]], dtype=float
    )
    """Reference coordinates of the nodes"""
    REF_CENTER: ClassVar[tuple[float, ...]] = (1 / 3, 1 / 3)
    """Reference coordinates where the search of a reference point starts"""
    GAUSS_POINTS: ClassVar[np.ndarray | None] = np.array(
        [[1 / 6, 1 / 6], [2 / 3, 1 / 6], [1 / 6, 2 / 3]], dtype=float
    )
    """Reference coordinates of the quadrature points (exact for the quadratic jacobian of the element)"""
    GAUSS_WEIGHTS: ClassVar[np.ndarray | None] = np.full(3, 1 / 6)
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
            derivatives along xi, then eta (2, 6)
        """
        # Barycentric coordinates and their gradients
        L = _barycentric(point)
        dL = np.array([[-1, 1, 0], [-1, 0, 1]], dtype=float)

        # Differentiate L(2L - 1) at the corners and 4 La Lb at the middles of the sides
        gradient = np.zeros((2, 6))
        for i in range(3):
            gradient[:, i] = (4 * L[i] - 1) * dL[:, i]
        for k, (a, b) in enumerate(_SIDES):
            gradient[:, 3 + k] = 4 * (L[a] * dL[:, b] + L[b] * dL[:, a])
        return gradient

    def shape_function(self, points: np.ndarray) -> tuple[np.ndarray, int]:
        """Return the values of the shape functions at points of the reference element.

        Parameters
        ----------
        points : ndarray
            reference coordinates (Npoint, 2), or of one point

        Returns
        -------
        values : ndarray
            values of the shape functions (Npoint, 1, 6)
        nb_shape_func : int
            number of shape functions
        """
        points = np.asarray(points, dtype=float).reshape(-1, 2)
        values = np.zeros((points.shape[0], 1, 6))
        for i, point in enumerate(points):
            # L(2L - 1) at the corners, 4 La Lb at the middles of the sides
            L = _barycentric(point)
            values[i, 0, :3] = L * (2 * L - 1)
            values[i, 0, 3:] = [4 * L[a] * L[b] for a, b in _SIDES]
        return values, 6

    def _ref_outside(self, point_ref: np.ndarray) -> float:
        """Return how far a reference point is out of the reference triangle (0 inside)."""
        return max(-point_ref[0], -point_ref[1], point_ref[0] + point_ref[1] - 1, 0)


_SIDES = ((0, 1), (1, 2), (2, 0))
"""Corners of the sides, in the order of their middle nodes"""


def _barycentric(point: np.ndarray) -> np.ndarray:
    """Return the barycentric coordinates of a point of the reference triangle (one by corner)."""
    return np.array([1 - point[0] - point[1], point[0], point[1]])
