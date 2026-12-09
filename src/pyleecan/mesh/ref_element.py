from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
from pydantic import Field

from pyleecan._core.pyleecan_model import PyleecanModel


class RefElement(PyleecanModel):
    """Store shape functions definition in the reference element.

    The isoparametric elements (RefQuad4, RefQuad9, RefTriangle6, RefLine3) define their nodes, shape functions,
    quadrature and reference domain; the real points, jacobian, reference points, inside test and areas are computed
    here from them.

    Attributes
    ----------
    epsilon : float, default 0.05, minimum 0.0
        Precision criterion
    """

    epsilon: float = Field(default=0.05, ge=0.0)

    REF_DIM: ClassVar[int] = 2
    """Dimension of the reference element (1: line, 2: surface)"""
    REF_CENTER: ClassVar[tuple[float, ...]] = (0.0, 0.0)
    """Reference coordinates where the search of a reference point starts"""
    GAUSS_POINTS: ClassVar[np.ndarray | None] = None
    """Reference coordinates of the quadrature points of the areas (None: no quadrature)"""
    GAUSS_WEIGHTS: ClassVar[np.ndarray | None] = None
    """Weights of the quadrature points"""
    NEWTON_MAX_ITER: ClassVar[int] = 50
    """Maximum number of iterations of the search of a reference point"""

    if TYPE_CHECKING:
        # Members of the daughter classes, for the type checkers
        # (not defined at runtime: no field, no method)

        def shape_function(self, *args: Any, **kwargs: Any) -> Any: ...

        def grad_shape_function(self, *args: Any, **kwargs: Any) -> Any: ...

        def _ref_outside(self, *args: Any, **kwargs: Any) -> Any: ...

    def get_element_area(self, element_coordinate: np.ndarray) -> np.ndarray:
        """Return the area of the elements (length for a line element), by Gauss quadrature.

        Parameters
        ----------
        element_coordinate : list or array
            the elements coordinates (Nelem, Nnode, 2 or 3), or of one element (Nnode, 2 or 3)

        Returns
        -------
        area: array
            area of the elements
        """
        if self.GAUSS_POINTS is None or self.GAUSS_WEIGHTS is None:
            raise NotImplementedError(
                f"{type(self).__name__}.get_element_area is not implemented."
            )
        coordinates = np.asarray(element_coordinate, dtype=float)
        if coordinates.ndim == 2:
            coordinates = coordinates[np.newaxis, :, :]

        # Sum the measure of the jacobian at the quadrature points
        area = np.zeros(coordinates.shape[0])
        for point, weight in zip(self.GAUSS_POINTS, self.GAUSS_WEIGHTS, strict=True):
            jacob = np.einsum(
                "dn,enc->edc", self.grad_shape_function(point), coordinates
            )
            area += weight * _jacobian_measure(jacob)

        return area

    def get_real_point(
        self, element_coordinate: np.ndarray, ref_pt: np.ndarray, nb_ref_pt: int = 1
    ) -> np.ndarray:
        """Return the coordinates in the element of points in the reference element.

        Parameters
        ----------
        element_coordinate : ndarray
            coordinates of the element (Nnode, 2 or 3)
        ref_pt : ndarray
            ref point(s)
        nb_ref_pt : int
            nb of ref points

        Returns
        -------
        real_points : ndarray
            points coordinate (nb_ref_pt, 2 or 3)
        """
        ref_points = np.asarray(ref_pt, dtype=float).reshape(nb_ref_pt, -1)
        values, _ = self.shape_function(ref_points)
        return values[:, 0, :] @ np.asarray(element_coordinate, dtype=float)

    def get_ref_point(
        self, element_coordinate: np.ndarray, point: np.ndarray
    ) -> np.ndarray:
        """Return the coordinate of the equivalent point in the ref element (Newton iterations).

        A line element gives its curvilinear coordinate and the distance of the point to the line divided by the
        length of the element (as RefSegmentP1).

        Parameters
        ----------
        element_coordinate : ndarray
            coordinates of the element
        point : ndarray
            coordinates of a point

        Returns
        -------
        point_ref : ndarray
            coordinates of the ref point (2 values)
        """
        point = np.asarray(point, dtype=float)
        coordinates = np.asarray(element_coordinate, dtype=float)[:, : point.size]
        size = np.ptp(coordinates, axis=0).max()

        # Solve x(point_ref) = point (least squares on a line: closest point of the line)
        point_ref = np.array(self.REF_CENTER, dtype=float)
        for _ in range(self.NEWTON_MAX_ITER):
            residual = point - self.get_real_point(coordinates, point_ref)[0]
            jacob = self.grad_shape_function(point_ref) @ coordinates
            step = np.linalg.lstsq(jacob.T, residual, rcond=None)[0]
            point_ref = point_ref + step
            if np.linalg.norm(step) < 1e-12:
                break

        # Return the curvilinear coordinate and the scaled distance to a line element
        if self.REF_DIM == 1:
            residual = point - self.get_real_point(coordinates, point_ref)[0]
            length = np.linalg.norm(coordinates[1] - coordinates[0])
            return np.array([point_ref[0], np.linalg.norm(residual) / length])
        if np.linalg.norm(
            point - self.get_real_point(coordinates, point_ref)[0]
        ) > 1e-9 * max(size, 1e-300):
            # Not converged (point far from a curved element): outside the reference domain
            return np.full(2, np.inf)
        return point_ref

    def interpolation(
        self, point: np.ndarray, node_coord: np.ndarray, field: np.ndarray
    ) -> np.ndarray:
        """Return interpolated value of the field in a element.

        Parameters
        ----------
        point : ndarray
            evaluation point
        node_coord : ndarray
            coordinates of the element nodes
        field : ndarray
            field to interpolate

        Returns
        -------
        value: array
            interpolated field

        """

        point_ref = self.get_ref_point(node_coord, point)
        values_ref, _ = self.shape_function(point_ref[: self.REF_DIM])

        interp_func = np.tensordot(values_ref, field, axes=([2], [0]))

        return interp_func

    def is_inside(
        self,
        element_coordinate: np.ndarray,
        point: np.ndarray,
        normal_t: np.ndarray | None = None,
    ) -> tuple[bool, float, float]:
        """Check if a point is inside the element defined by its coordinates (within epsilon).

        Parameters
        ----------
        element_coordinate : ndarray
            coordinates of the element
        point : ndarray
            coordinates of the checked point
        normal_t : ndarray
            (optional) normal of another element: not handled by the isoparametric elements

        Returns
        -------
        is_inside: bool
            true if the point is inside the element
        a, b : float
            coordinates of the point in the reference element (a line element: curvilinear coordinate, scaled
            distance to the line)
        """
        if normal_t is not None:
            raise NotImplementedError(
                f"{type(self).__name__}.is_inside does not compare the normals (normal_t)"
            )
        point_ref = self.get_ref_point(element_coordinate, point)
        is_inside = bool(self._ref_outside(point_ref) <= self.epsilon)
        return is_inside, float(point_ref[0]), float(point_ref[1])

    def jacobian(
        self, point: np.ndarray, element_coordinate: np.ndarray
    ) -> tuple[np.ndarray, float]:
        """Compute the jacobian matrix and its measure at a point of the reference element.

        Parameters
        ----------
        point : ndarray
            coordinates of the point in the reference element
        element_coordinate : ndarray
            coordinates of the element

        Returns
        -------
        jacob : ndarray
            Jacobian matrix (REF_DIM, 2 or 3): derivatives of the real coordinates along each reference one
        det_jacob : float
            Measure of the jacobian: determinant (2D element in the plane), norm of the cross product (2D element in
            space) or norm (line element)
        """
        jacob = self.grad_shape_function(point) @ np.asarray(
            element_coordinate, dtype=float
        )
        return jacob, float(_jacobian_measure(jacob[np.newaxis])[0])


def _jacobian_measure(jacob: np.ndarray) -> np.ndarray:
    """Return the measure of jacobian matrices (Nelem, REF_DIM, 2 or 3): length, area in the plane or in space."""
    if jacob.shape[1] == 1:
        return np.linalg.norm(jacob[:, 0, :], axis=-1)
    if jacob.shape[2] == 2:
        return np.abs(np.linalg.det(jacob))
    return np.linalg.norm(np.cross(jacob[:, 0, :], jacob[:, 1, :]), axis=-1)
