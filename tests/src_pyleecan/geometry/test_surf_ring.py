"""SurfRing: reference point, discretization and rotation of a ring."""

import numpy as np
import pytest

from pyleecan.geometry.circle import Circle
from pyleecan.geometry.surf_ring import SurfRing


def test_surf_ring():
    """Reference point in the ring, points on its two circles, rotated with it."""
    ring = SurfRing(out_surf=Circle(radius=2), in_surf=Circle(radius=1))

    # Reference point: middle of the first half of each circle
    assert ring.comp_point_ref(is_set=True) == pytest.approx(1.5j)
    assert ring.point_ref == pytest.approx(1.5j)

    # Points of the discretization on the two circles
    points = ring.discretize(Npoint=3)
    assert len(points) == 16 and len(ring.discretize()) > 16
    assert {round(abs(point), 9) for point in points} == {1, 2}

    # Rotation of the reference point
    ring.rotate(np.pi)
    assert ring.point_ref == pytest.approx(-1.5j)
