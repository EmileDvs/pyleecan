"""NotchEvenDist.build_geometry_key: the surfaces of the keys in the notches."""

from pyleecan.machine.lam_slot import LamSlot
from pyleecan.machine.notch_even_dist import NotchEvenDist
from pyleecan.material.material import Material
from pyleecan.slot.slot_w10 import SlotW10


def test_key_without_label():
    """A key of a notch without label gets the label of its lamination."""
    lam = LamSlot(Rint=0.05, Rext=0.1, is_internal=True, is_stator=False)
    notch = NotchEvenDist(
        alpha=0,
        notch_shape=SlotW10(Zs=4, W0=5e-3, W1=5e-3, W2=5e-3, H0=0, H1=0, H2=5e-3),
        key_mat=Material(),
    )
    surfaces = notch.build_geometry_key(index=0, lam=lam)
    assert len(surfaces) == 4
    assert surfaces[0].label.startswith(lam.get_label())
