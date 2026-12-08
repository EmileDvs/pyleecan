from os.path import join

import matplotlib.pyplot as plt
import pytest
from numpy import pi

from pyleecan.geometry.segment import Segment
from pyleecan.geometry.surf_line import SurfLine
from pyleecan.machine.lamination import Lamination
from pyleecan.machine.utils.labels import HOLEV_LAB
from pyleecan.slot.hole_ud import HoleUD
from pyleecan.slot.ventilation_circ import VentilationCirc


def test_HoleUD_vent_plot(tmp_path):
    """Square vents (HoleUD) on the axes of the poles, circular ones between them.

    Their area drawn for each symmetry (the vents on the cut halved), the plots.
    """
    plt.close("all")

    test_obj = Lamination(is_internal=True, Rint=0.1, Rext=0.2, is_stator=False, L1=0.7)
    # Square Vent as HoleUD align on Ox axis
    vent = HoleUD(Zh=8)
    line_list = list()
    W = 0.01
    C = 0.15
    line_list.append(Segment(begin=C - W - 1j * W, end=C + W - 1j * W))
    line_list.append(Segment(begin=C + W - 1j * W, end=C + W + 1j * W))
    line_list.append(Segment(begin=C + W + 1j * W, end=C - W + 1j * W))
    line_list.append(Segment(begin=C - W + 1j * W, end=C - W - 1j * W))
    vent.surf_list = [SurfLine(line_list=line_list, label=HOLEV_LAB)]
    # Circular Vent on "tooth" axis
    vent2 = VentilationCirc(Zh=8, H0=0.15, D0=0.02, Alpha0=pi / 8)

    test_obj.axial_vent = [vent, vent2]

    # Check the vents drawn (sym, number of square and circular surfaces): their area
    Svent = test_obj.comp_surfaces()["Svent"]
    assert Svent == pytest.approx(8 * (4 * W**2 + pi * 0.01**2))
    for sym, n_square, n_circ in [(1, 8, 8), (2, 5, 4), (4, 3, 2)]:
        surfaces = test_obj.build_geometry(sym=sym)
        vents = [surf for surf in surfaces if "_Ventilation_" in surf.label]
        assert sum("_R0-" in surf.label for surf in vents) == n_square
        assert sum("_R1-" in surf.label for surf in vents) == n_circ
        area = sym * sum(surf.comp_surface() for surf in vents)
        assert area == pytest.approx(Svent, rel=1e-3)

    test_obj.plot(is_show_fig=False, save_path=join(tmp_path, "Vent_nosym.png"))
    test_obj.plot(is_show_fig=False, sym=2, save_path=join(tmp_path, "Vent_sym2.png"))
    test_obj.plot(is_show_fig=False, sym=4, save_path=join(tmp_path, "Vent_sym4.png"))
    assert len(list(tmp_path.glob("Vent_*.png"))) == 3
