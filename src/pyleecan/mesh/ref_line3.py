from __future__ import annotations

from typing import ClassVar

import numpy as np

from pyleecan.mesh.ref_element import RefElement
from pyleecan.mesh.utils.lagrange import lagrange_1d


class RefLine3(RefElement):
    """Store quadratic line elements (3 nodes) for 2D mesh.

    Reference segment [-1, 1]: the two ends, then the middle (order of VTK and gmsh). The reference point of a real
    point is its curvilinear coordinate and its distance to the line divided by the length of the element (as
    RefSegmentP1).
    """

    NODES: ClassVar[np.ndarray] = np.array([-1, 1, 0], dtype=float)
    """Reference coordinates of the nodes"""
    REF_DIM: ClassVar[int] = 1
    """Dimension of the reference element (1: line, 2: surface)"""
    REF_CENTER: ClassVar[tuple[float, ...]] = (0.0,)
    """Reference coordinates where the search of a reference point starts"""
    GAUSS_POINTS: ClassVar[np.ndarray | None] = np.polynomial.legendre.leggauss(5)[0][
        :, np.newaxis
    ]
    """Reference coordinates of the quadrature points (5 Gauss-Legendre points)"""
    GAUSS_WEIGHTS: ClassVar[np.ndarray | None] = np.polynomial.legendre.leggauss(5)[1]
    """Weights of the quadrature points"""

    def grad_shape_function(self, point: np.ndarray) -> np.ndarray:
        """Return the derivative of the shape functions at a point of the reference element.

        Parameters
        ----------
        point : ndarray
            reference coordinate (first value)

        Returns
        -------
        gradient : ndarray
            derivatives along the reference coordinate (1, 3)
        """
        return lagrange_1d(self.NODES, np.ravel(point)[0])[1][np.newaxis, :]

    def shape_function(self, points: np.ndarray) -> tuple[np.ndarray, int]:
        """Return the values of the shape functions at points of the reference element.

        Parameters
        ----------
        points : ndarray
            reference coordinates (Npoint, 1 or 2: the first value), or of one point

        Returns
        -------
        values : ndarray
            values of the shape functions (Npoint, 1, 3)
        nb_shape_func : int
            number of shape functions
        """
        points = np.atleast_2d(np.asarray(points, dtype=float))[:, :1]
        values = np.array([lagrange_1d(self.NODES, x)[0] for x in points[:, 0]])
        return values[:, np.newaxis, :], 3

    def _ref_outside(self, point_ref: np.ndarray) -> float:
        """Return how far a reference point is out of the reference segment (0 on it): along it, or off the line."""
        return max(abs(point_ref[0]) - 1, abs(point_ref[1]), 0)
