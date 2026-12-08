from os.path import join

import matplotlib.pyplot as plt
import pytest
from numpy import pi

from pyleecan.geometry.circle import Circle


class Test_split_line:
    """Unittest for splitting surface with lines."""

    def test_splitting_circle(self, tmp_path):
        """Test cutting a circle."""

        # Ref circle
        circle = Circle(radius=1, center=0, point_ref=0)
        # Cut the circle in half
        cut, _ = circle.split_line(Z1=0, Z2=1, is_join=True)  # Get top
        # Cut the result
        cut2, _ = cut.split_line(Z1=1j, Z2=1, is_join=True)  # Get Top
        # Reverse second cut side
        _, cut3 = cut.split_line(Z1=1j, Z2=1, is_join=True)  # Get bot

        # Check the areas: half disk, its segment above the chord from 1j to 1, the rest (arcs discretized)
        assert cut.comp_surface() == pytest.approx(pi / 2, rel=1e-4)
        assert cut2.comp_surface() == pytest.approx(pi / 4 - 1 / 2, rel=1e-4)
        assert cut3.comp_surface() == pytest.approx(pi / 4 + 1 / 2, rel=1e-4)
        assert cut2.point_ref.real > 0.5 and cut2.point_ref.imag > 0.5

        # Plot the result
        plt.close("all")
        cut.plot(color="r", edgecolor="r", is_show_fig=False)
        fig = plt.gcf()
        cut2.plot(
            fig=fig, color="g", edgecolor="g", is_disp_point_ref=True, is_show_fig=False
        )
        circle.plot(
            fig=fig,
            color=(0, 0, 0, 0),
            edgecolor="k",
            linestyle="--",
            is_show_fig=False,
        )
        fig.savefig(join(tmp_path, "test_split_circle_1.png"))

        plt.close("all")
        cut.plot(color="r", edgecolor="r", is_show_fig=False)
        fig = plt.gcf()
        cut3.plot(
            fig=fig, color="g", edgecolor="g", is_disp_point_ref=True, is_show_fig=False
        )
        circle.plot(
            fig=fig,
            color=(0, 0, 0, 0),
            edgecolor="k",
            linestyle="--",
            is_show_fig=False,
        )
        fig.savefig(join(tmp_path, "test_split_circle_2.png"))
