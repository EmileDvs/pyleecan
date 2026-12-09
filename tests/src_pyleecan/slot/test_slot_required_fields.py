"""Slots and holes: the dimensions to give, None refused, accepted in the files and converters."""

import pytest

from pyleecan._core.errors import CheckTypeError
from pyleecan._core.incomplete import incomplete_object
from pyleecan._core.io.load import load
from pyleecan.slot.hole_m60 import HoleM60
from pyleecan.slot.hole_m61 import HoleM61
from pyleecan.slot.hole_m62 import HoleM62
from pyleecan.slot.hole_m63 import HoleM63
from pyleecan.slot.slot_w11 import SlotW11
from pyleecan.slot.slot_w11_2 import SlotW11_2
from pyleecan.slot.slot_w23 import SlotW23

NEEDED = {
    SlotW11: ["W0", "H0", "H1", "H2", "R1"],
    SlotW11_2: ["W0", "H0", "H1", "H2", "R1"],
    SlotW23: ["W0", "H0", "H1", "H2"],
    HoleM60: ["W0", "W1", "W2", "W3", "H0", "H1"],
    HoleM61: ["W0", "W3", "H0", "H1", "H2"],
    HoleM62: ["W0", "H0", "H1"],
    HoleM63: ["W0", "H0", "H1"],
}
"""Dimensions without default of each class"""


@pytest.mark.parametrize("cls", NEEDED)
def test_fields_to_give(cls, tmp_path):
    """The dimensions without default are asked, None refused; files and converters accept missing ones."""
    names = NEEDED[cls]
    with pytest.raises(CheckTypeError) as error:
        cls()
    assert str(error.value) == f"You must set {', '.join(names)} ({cls.__name__})"
    with pytest.raises(CheckTypeError):
        cls(**{**dict.fromkeys(names, 0.01), "W0": None})
    obj = cls(**dict.fromkeys(names, 0.01))
    with pytest.raises(CheckTypeError):
        obj.W0 = None

    # Save and load an object with missing values (files, converters)
    empty = incomplete_object(cls, H0=0.02)
    assert empty.H0 == 0.02
    assert all(getattr(empty, name) is None for name in names if name != "H0")
    path = (tmp_path / "obj.json").as_posix()
    empty.save(path)
    assert load(path) == empty
    data = {"__class__": cls.__name__, "H0": 0.02}
    assert load(data) == empty  # Fields not in the file
