"""Surfaces: default edge colors of get_patches, FEMM_dict of draw_FEMM, reference point, discretization."""

import pytest
from matplotlib.colors import to_rgba

from pyleecan._core.errors import CheckTypeError
from pyleecan.definitions import config_dict
from pyleecan.geometry.arc3 import Arc3
from pyleecan.geometry.circle import Circle
from pyleecan.geometry.polar_arc import PolarArc
from pyleecan.geometry.surf_line import SurfLine
from pyleecan.geometry.trapeze import Trapeze

COLOR_DICT = config_dict["PLOT"]["COLOR_DICT"]
"""Colors of the plots"""


@pytest.mark.parametrize(
    "is_edge_only, key", [(False, "PATCH_EDGE"), (True, "PATCH_EDGE_ALPHA")]
)
def test_default_edgecolor(is_edge_only, key):
    """The edges of the patches have the colors of the configuration by default."""
    (patch,) = Circle(center=0, radius=1).get_patches(is_edge_only=is_edge_only)
    assert patch.get_edgecolor() == to_rgba(COLOR_DICT[key])


def test_dashed_edgecolor():
    """A color with a line style ("r--") gives both."""
    (patch,) = Circle(center=0, radius=1).get_patches(edgecolor="r--")
    assert patch.get_edgecolor() == to_rgba("r")
    assert patch.get_linestyle() == "--"


def test_surf_line_without_lines_has_no_patch():
    """A SurfLine without lines has no patch."""
    assert SurfLine(line_list=[]).get_patches() == []


def test_draw_femm_needs_femm_dict():
    """draw_FEMM needs the FEMM properties of the surfaces."""
    with pytest.raises(ValueError, match="FEMM_dict"):
        Circle(center=0, radius=1).draw_FEMM(femm=None)


def test_discretize_npoint():
    """Npoint points on each line of the surface."""
    trapeze = Trapeze(point_ref=5, height=1, W1=1, W2=2)
    assert len(trapeze.discretize(Npoint=2)) == 12
    polar = PolarArc(point_ref=5, height=1, angle=0.5)
    assert len(polar.discretize(2)) == 12 and len(polar.discretize()) > 12


@pytest.mark.parametrize(
    "cls, values",
    [
        (SurfLine, {"line_list": [Arc3(begin=1, end=-1), Arc3(begin=-1, end=1)]}),
        (PolarArc, {"height": 1, "angle": 0.5}),
        (Trapeze, {"height": 1, "W1": 1, "W2": 2}),
    ],
    ids=["SurfLine", "PolarArc", "Trapeze"],
)
def test_point_ref_required(cls, values):
    """A surface always has a reference point: None is refused."""
    with pytest.raises(CheckTypeError):
        cls(point_ref=None, **values)
