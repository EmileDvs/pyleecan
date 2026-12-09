"""LamSlot and its daughters: the objects a complete lamination always has."""

import pytest

from pyleecan._core.errors import CheckTypeError
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.machine.lam_slot_mag import LamSlotMag
from pyleecan.machine.lam_slot_multi import LamSlotMulti
from pyleecan.machine.lam_slot_wind import LamSlotWind


@pytest.mark.parametrize(
    "cls, name",
    [
        (LamSlot, "slot"),
        (LamSlotWind, "winding"),
        (LamSlotMag, "magnet"),
        (LamSlotMulti, "alpha"),
    ],
)
def test_required(cls, name):
    """None refused for the slot, winding, magnet or angles of a lamination."""
    with pytest.raises(CheckTypeError):
        cls(**{name: None})
