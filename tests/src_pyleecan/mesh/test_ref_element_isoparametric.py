"""Isoparametric reference elements: RefQuad4, RefQuad9, RefTriangle6, RefLine3.

Shape functions, real and reference points, inside test, jacobian and areas, on straight (affine) and curved elements.
"""

import numpy as np
import pytest

from pyleecan.mesh.ref_line3 import RefLine3
from pyleecan.mesh.ref_quad4 import RefQuad4
from pyleecan.mesh.ref_quad9 import RefQuad9
from pyleecan.mesh.ref_triangle6 import RefTriangle6

SURFACES = [RefQuad4, RefQuad9, RefTriangle6]
"""Surface elements"""
ELEMENTS = [*SURFACES, RefLine3]
"""Every isoparametric element"""
REF_AREA = {RefQuad4: 4, RefQuad9: 4, RefTriangle6: 0.5}
"""Area of the reference elements"""
INSIDE = {
    RefQuad4: [0.3, -0.6],
    RefQuad9: [0.3, -0.6],
    RefTriangle6: [0.2, 0.5],
    RefLine3: [0.4],
}
"""A point of each reference element"""
A = np.array([[2.0, 0.5], [-0.3, 1.5]])
"""Linear part of the affine map of the straight elements"""
B = np.array([1.0, -2.0])
"""Translation of the affine map of the straight elements"""


def ref_nodes(element):
    """Reference coordinates of the nodes (Nnode, REF_DIM)."""
    return element.NODES.reshape(len(element.NODES), -1)


@pytest.mark.parametrize("cls", ELEMENTS)
def test_shape_functions(cls):
    """1 at their node, 0 at the others, sum 1; gradients summing to 0, as the finite differences."""
    element = cls()
    nodes = ref_nodes(element)
    values, nb = element.shape_function(nodes)
    assert nb == len(nodes)
    np.testing.assert_allclose(values[:, 0, :], np.eye(nb), atol=1e-14)

    point = np.array(INSIDE[cls], dtype=float)
    assert element.shape_function(point)[0].sum() == pytest.approx(1)
    gradient = element.grad_shape_function(point)
    np.testing.assert_allclose(gradient.sum(axis=1), 0, atol=1e-13)
    for d in range(point.size):
        step = np.zeros(point.size)
        step[d] = 1e-6
        diff = (
            element.shape_function(point + step)[0]
            - element.shape_function(point - step)[0]
        )[0, 0] / 2e-6
        np.testing.assert_allclose(gradient[d], diff, atol=1e-8)


@pytest.mark.parametrize("cls", SURFACES)
def test_affine_surface(cls):
    """A straight element (affine image of the reference one): real and reference points, jacobian, area, inside."""
    element = cls(epsilon=1e-9)
    coordinates = ref_nodes(element) @ A.T + B
    point = np.array(INSIDE[cls])

    # Map a reference point to the element and back
    real = element.get_real_point(coordinates, point)[0]
    np.testing.assert_allclose(real, A @ point + B)
    np.testing.assert_allclose(
        element.get_ref_point(coordinates, real), point, atol=1e-12
    )

    # Check the jacobian (constant) and the area
    jacob, det = element.jacobian(point, coordinates)
    np.testing.assert_allclose(jacob, A.T)
    assert det == pytest.approx(abs(np.linalg.det(A)))
    assert element.get_element_area(coordinates)[0] == pytest.approx(
        REF_AREA[cls] * abs(np.linalg.det(A))
    )

    # Check a point inside, a point outside
    assert element.is_inside(coordinates, real)[0]
    assert not element.is_inside(coordinates, A @ np.array([1.5, 1.5]) + B)[0]


@pytest.mark.parametrize("cls", SURFACES)
def test_interpolation(cls):
    """A field of the degree of the element interpolated exactly (linear, or quadratic for the quadratic ones)."""
    element = cls()
    coordinates = ref_nodes(element) @ A.T + B

    def field(xy):
        x, y = xy[..., 0], xy[..., 1]
        return 1 + 2 * x - y + (0 if cls is RefQuad4 else 0.5 * x * y - 0.2 * y**2)

    # A field of the real coordinates has the degree of the element in the reference ones (affine element)
    real = element.get_real_point(coordinates, np.array(INSIDE[cls]))[0]
    value = element.interpolation(real, coordinates, field(coordinates))
    assert np.ravel(value)[0] == pytest.approx(field(real))


@pytest.mark.parametrize("cls", [RefQuad9, RefTriangle6])
def test_curved_surface(cls):
    """A curved element (nodes on a ring sector): back and forth between real and reference points, area."""
    element = cls(epsilon=1e-9)

    # Map the reference nodes on a sector of ring (radius 1 to 2, angle 0 to 0.6 rad)
    def ring(ref):
        if cls is RefQuad9:
            radius, angle = 1.5 + ref[:, 0] / 2, 0.3 + 0.3 * ref[:, 1]
        else:
            radius, angle = 1 + ref[:, 0] + ref[:, 1], 0.6 * ref[:, 1]
        return np.column_stack([radius * np.cos(angle), radius * np.sin(angle)])

    coordinates = ring(ref_nodes(element))
    point = np.array(INSIDE[cls])
    real = element.get_real_point(coordinates, point)[0]
    np.testing.assert_allclose(
        element.get_ref_point(coordinates, real), point, atol=1e-10
    )
    assert element.is_inside(coordinates, real)[0]
    assert not element.is_inside(coordinates, np.array([3.0, 0.0]))[0]

    # The area of the ring sector of the quadrangle, within the error of the quadratic arcs
    if cls is RefQuad9:
        assert element.get_element_area(coordinates)[0] == pytest.approx(
            0.6 * (4 - 1) / 2, rel=1e-3
        )


def test_line3():
    """A line on a parabola: reference point and distance to it, length, inside test."""
    element = RefLine3(epsilon=1e-6)

    # Define the parabola y = x**2 on [-1, 1] (ends, then middle)
    coordinates = np.array([[-1.0, 1.0], [1.0, 1.0], [0.0, 0.0]])
    real = element.get_real_point(coordinates, np.array([0.4]))[0]
    np.testing.assert_allclose(real, [0.4, 0.16])
    s, t = element.get_ref_point(coordinates, real)
    assert s == pytest.approx(0.4) and t == pytest.approx(0, abs=1e-12)
    assert element.is_inside(coordinates, real)[0]
    assert not element.is_inside(coordinates, np.array([0.4, 0.5]))[0]

    # Check the length of the parabola arc: sqrt(5) + asinh(2) / 2
    length = np.sqrt(5) + np.arcsinh(2) / 2
    assert element.get_element_area(coordinates)[0] == pytest.approx(length, rel=1e-3)
    jacob, det = element.jacobian(np.array([0.0]), coordinates)
    np.testing.assert_allclose(jacob, [[1.0, 0.0]])
    assert det == pytest.approx(1)


def test_several_elements():
    """The areas of several elements at once, in the plane and in space."""
    element = RefQuad4()
    square = RefQuad4.NODES / 2  # side 1
    coordinates = np.array([square, 2 * square])
    np.testing.assert_allclose(element.get_element_area(coordinates), [1, 4])
    in_space = np.column_stack(
        [square[:, 0], square[:, 1] / np.sqrt(2), square[:, 1] / np.sqrt(2)]
    )
    assert element.get_element_area(in_space)[0] == pytest.approx(1)


def test_normal_refused():
    """The isoparametric elements do not compare normals."""
    with pytest.raises(NotImplementedError, match="normal_t"):
        RefQuad4().is_inside(RefQuad4.NODES, np.zeros(2), normal_t=np.array([0, 0, 1]))
