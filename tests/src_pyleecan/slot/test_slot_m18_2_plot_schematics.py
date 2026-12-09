"""SlotM18_2.plot_schematics: the dimensions of the schematics."""

from pyleecan.slot.slot_m18_2 import SlotM18_2


def test_schematics_m18_2():
    """Schematics of SlotM18_2: its two heights, from the bore and from the gap."""
    _, ax = SlotM18_2().plot_schematics(is_default=True, is_show_fig=False)
    labels = {text.get_text() for text in ax.texts} - {""}
    assert labels == {"H0_bore", "H0_gap"}
