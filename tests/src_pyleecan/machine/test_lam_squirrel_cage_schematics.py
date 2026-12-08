"""Schematics of the short-circuit ring of LamSquirrelCage.

The images of the machine dimensions of the GUI: tools/gui/draw_dimension_schematics.py.
"""

from pyleecan.machine.lam_squirrel_cage import LamSquirrelCage


def test_plot_schematics_scr(tmp_path):
    """Schematics of the short-circuit ring, with and without its dimensions."""
    file_path = tmp_path / "ShortCircuitRing_schematics.png"
    LamSquirrelCage().plot_schematics_scr(
        is_default=True, is_show_fig=False, save_path=str(file_path)
    )
    assert file_path.is_file()

    # The main lines without the schematics (a NameError: the ends of the ring set by the schematics)
    _fig, ax = LamSquirrelCage().plot_schematics_scr(
        is_default=True, is_add_schematics=False, is_show_fig=False
    )
    assert len(ax.lines) > 0
