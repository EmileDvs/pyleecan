"""SlotW11, SlotW11_2, SlotW23: the slot widths of a constant tooth."""

import pytest

from pyleecan._core.errors import SlotCheckError
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.slot.slot_w11 import SlotW11
from pyleecan.slot.slot_w11_2 import SlotW11_2
from pyleecan.slot.slot_w23 import SlotW23


@pytest.mark.parametrize("cls", [SlotW11, SlotW11_2, SlotW23])
def test_constant_tooth(cls):
    """W1 and W2 needed, or W3 with a constant tooth (W1 and W2 computed)."""
    values = dict(W0=5e-3, H0=1e-3, H1=2e-3, H2=0.03)
    if cls is not SlotW23:
        values["R1"] = 1e-3
    lam = LamSlot(Rint=0.1, Rext=0.2, is_internal=False)

    # Check a slot without W1 and W2
    lam.slot = cls(Zs=36, **values)
    with pytest.raises(SlotCheckError, match="W1 and W2"):
        lam.slot.comp_surface(lam=lam)

    # Check a constant tooth, without then with its width W3
    lam.slot = cls(Zs=36, is_cstt_tooth=True, **values)
    with pytest.raises(SlotCheckError, match="W3"):
        lam.slot.comp_surface(lam=lam)
    lam.slot.W3 = 9e-3
    lam.slot.check(lam=lam)
    assert lam.slot.comp_surface(lam=lam) > 0
    assert lam.slot.W1 > 0 and lam.slot.W2 > 0
