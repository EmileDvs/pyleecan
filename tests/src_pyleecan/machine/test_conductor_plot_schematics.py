"""Schematics of the conductors of a winding (images of the GUI): the dimensions drawn."""

import matplotlib.pyplot as plt
import pytest

from pyleecan.machine.cond_type11 import CondType11
from pyleecan.machine.cond_type12 import CondType12


@pytest.mark.parametrize(
    "cls, is_single, labels",
    [
        (CondType11, False, {"Insulator thickness", "Strand height", "Strand width"}),
        (
            CondType11,
            True,
            {"Insulator thickness", "Conductor height", "Conductor width"},
        ),
        (
            CondType12,
            False,
            {"Insulator thickness", "Overall diameter", "Strand diameter"},
        ),
        (CondType12, True, {"Insulator thickness", "Conductor diameter"}),
    ],
)
def test_plot_schematics(cls, is_single, labels, tmp_path):
    """The dimensions of the conductor (several strands, or a single one), and the image written."""
    path = tmp_path / f"{cls.__name__}.png"
    _fig, ax = cls().plot_schematics(
        is_default=True,
        is_add_schematics=True,
        is_add_main_line=True,
        save_path=str(path),
        is_show_fig=False,
        is_single=is_single,
    )
    assert labels <= {text.get_text() for text in ax.texts}
    assert path.is_file()
    plt.close("all")
