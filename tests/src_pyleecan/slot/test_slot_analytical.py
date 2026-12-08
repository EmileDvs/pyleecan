"""Analytical methods of the slots and holes, on the cases of their test_<slot>_meth.py files.

Each method listed in the CHECKED table of a test module is checked on each of its CASES: its value is the expected
one of the case (relative tolerance DELTA of the module), and the numerical method of Slot or Hole gives the same value
(the tolerance of the table; None: not compared).
"""

import importlib.util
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
