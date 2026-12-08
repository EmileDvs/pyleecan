"""Analytical methods of the slots and holes, on the cases of their test_<slot>_meth.py files.

Each method listed in the CHECKED table of a test module is checked on each of its CASES: its value is the expected
one of the case (relative tolerance DELTA of the module), and the numerical method of Slot or Hole gives the same value
(the tolerance of the table; None: not compared). build_geometry_active in the table: the labels and positions of the
winding surfaces.
"""

import importlib.util
import itertools
from pathlib import Path

import pytest

from pyleecan.slot.hole import Hole
from pyleecan.slot.slot import Slot

KEYS = {
    "comp_surface": ("S_exp",),
    "comp_surface_active": ("SW_exp", "SA_exp"),
    "comp_surface_opening": ("SO_exp",),
    "comp_height": ("H_exp",),
    "comp_height_active": ("HW_exp", "HA_exp"),
    "comp_angle_opening": ("Ao",),
    "comp_angle_active_eq": ("Aw",),
    "comp_radius_mec": ("Rmec",),
}
"""Keys of the expected value of each method in the cases (winding or magnet for the active part)"""


def load_modules():
    """Test modules of the slots and holes with a CHECKED table, by name."""
    modules = {}
    for path in sorted(Path(__file__).parent.glob("test_*_meth.py")):
        spec = importlib.util.spec_from_file_location(f"slot_cases.{path.stem}", path)
        assert spec is not None and spec.loader is not None  # A file found by glob
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if hasattr(module, "CHECKED"):
            modules[path.stem.removeprefix("test_").removesuffix("_meth")] = module
    return modules


MODULES = load_modules()
"""Test modules with a CHECKED table, by slot or hole name"""

PARAMS = [
    pytest.param(name, method, index, id=f"{name}-{method}-{index}")
    for name, module in MODULES.items()
    for method in module.CHECKED
    if method in KEYS
    for index in range(len(module.CASES))
]
"""Module, method and index of the case of each check"""


@pytest.mark.parametrize("name, method, index", PARAMS)
def test_analytical(name, method, index):
    """The method gives the value of the case, and the one of the numerical method of Slot or Hole."""
    module = MODULES[name]
    case = module.CASES[index]
    lam = case["test_obj"].model_copy(deep=True)
    obj = lam.hole[0] if hasattr(lam, "hole") else lam.slot
    if method == "comp_radius_mec":
        value = lam.comp_radius_mec()  # Method of the lamination
    else:
        value = getattr(obj, method)(lam=lam)

    # Expected value of the case
    key = next(key for key in KEYS[method] if key in case)
    assert value == pytest.approx(case[key], rel=module.DELTA)

    # Numerical method of the base class (Ndisc: number of points of the discretization)
    numerical = module.CHECKED[method]
    if numerical is None:
        return
    rel, Ndisc = numerical if isinstance(numerical, tuple) else (numerical, None)
    base = Hole if isinstance(obj, Hole) else Slot
    kwargs = {"Ndisc": Ndisc} if Ndisc else {}
    assert value == pytest.approx(
        getattr(base, method)(obj, lam=lam, **kwargs), rel=rel
    )


GEOMETRY = [
    pytest.param(name, index, id=f"{name}-{index}")
    for name, module in MODULES.items()
    if "build_geometry_active" in module.CHECKED
    for index in range(len(module.CASES))
]
"""Module and index of the case of each check of build_geometry_active"""


@pytest.mark.parametrize("name, index", GEOMETRY)
def test_build_geometry_active(name, index):
    """Winding surfaces of 3 layers and 2 columns.

    Labels in order, first column on the side y < 0, layers from the bore.
    """
    lam = MODULES[name].CASES[index]["test_obj"].model_copy(deep=True)
    surf_list = lam.slot.build_geometry_active(Nrad=3, Ntan=2, lam=lam)

    # Labels: radial index first, then tangential
    prefix = "Stator" if lam.is_stator else "Rotor"
    labels = [
        f"{prefix}_Winding_R{rad}-T{tan}-S0" for tan in range(2) for rad in range(3)
    ]
    assert [surf.label for surf in surf_list] == labels

    # Tangential position of the columns
    points = [surf.point_ref for surf in surf_list]
    assert all(point.imag < 0 for point in points[:3])
    assert all(point.imag > 0 for point in points[3:])

    # Radial position of the layers: from the bore to the bottom of the slot
    sign = -1 if lam.is_internal else 1
    for column in (points[:3], points[3:]):
        assert all(
            sign * (inner.real - outer.real) < 0
            for inner, outer in itertools.pairwise(column)
        )
