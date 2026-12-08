"""Figures (scidatatool/plot/figure.py)."""

import logging
import sys
from types import SimpleNamespace

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.artist import Artist
from matplotlib.patches import Circle, Polygon, Rectangle

from pyleecan import load_machine
from pyleecan.scidatatool.plot.figure import add_patch, set_equal_limits, show_fig

PATCHES = {
    "polygon": lambda: Polygon(np.array([[0, 1], [3, -2], [5, 8]])),
    "nan": lambda: Polygon(np.array([[0, 1], [np.nan, 2], [5, 8]])),
    "empty": lambda: Polygon(np.zeros((0, 2))),
    "circle": lambda: Circle((1, 2), 3),
    "rectangle": lambda: Rectangle((1, 2), 3, 4),
}


def limits(add, patches):
    _, ax = plt.subplots()
    for patch in patches:
        add(ax, patch)
    ax.autoscale_view()
    result = [*ax.dataLim.extents, *ax.get_xlim(), *ax.get_ylim()]
    ax.relim()
    return [*result, *ax.dataLim.extents], [type(patch) for patch in ax.patches]


@pytest.mark.parametrize("name", PATCHES)
def test_add_patch(name):
    """Same limits and patches as matplotlib."""
    for first in ((), (Circle((0, 0), 0.5),)):
        patches = [*first, PATCHES[name]()]
        expected = limits(lambda ax, patch: ax.add_patch(patch), patches)
        patches = [*(Circle((0, 0), 0.5) for _ in first), PATCHES[name]()]
        result = limits(add_patch, patches)
        np.testing.assert_array_equal(result[0], expected[0])
        assert result[1] == expected[1]


def test_machine_limits(monkeypatch):
    machine = load_machine("Toyota_Prius")
    _, ax = machine.plot(is_show_fig=False)
    monkeypatch.setattr(
        "pyleecan.machine.machine.add_patch", lambda ax, patch: ax.add_patch(patch)
    )
    monkeypatch.setattr(
        "pyleecan.machine.lam_slot_wind.add_patch",
        lambda ax, patch: ax.add_patch(patch),
    )
    _, expected = machine.plot(is_show_fig=False)
    np.testing.assert_allclose(ax.dataLim.extents, expected.dataLim.extents)
    assert ax.get_xlim() == expected.get_xlim()
    assert len(ax.patches) == len(expected.patches)


@pytest.mark.parametrize(
    "xlim, ylim, expected_x, expected_y",
    [
        # Narrow range of x on a wide figure: x widened around its center
        ((0.1, 0.12), (-0.03, 0.03), "widened", (-0.03, 0.03)),
        # Inverted axis of x: its order kept
        ((0.12, 0.1), (-0.03, 0.03), "widened", (-0.03, 0.03)),
        # Wide range of x: y widened
        ((0, 1), (0, 0.01), (0, 1), "widened"),
    ],
)
def test_set_equal_limits(xlim, ylim, expected_x, expected_y, caplog):
    """Equal aspect with the limits given.

    Equal aspect: the limits given shown, the short one widened to fill the axes; no warning; a later artist does not
    change them.
    """
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot([0.11], [0])
    with caplog.at_level(logging.WARNING, logger="matplotlib"):
        set_equal_limits(ax, xlim, ylim)
        fig.canvas.draw()
    assert not caplog.records
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()

    # The axes filled with an equal aspect
    box = ax.get_window_extent()
    assert abs(y1 - y0) / abs(x1 - x0) == pytest.approx(box.height / box.width)
    for given, (low, high), expected in [
        (xlim, (x0, x1), expected_x),
        (ylim, (y0, y1), expected_y),
    ]:
        if expected == "widened":
            assert (high - low) * (given[1] - given[0]) > (given[1] - given[0]) ** 2
            assert (low + high) / 2 == pytest.approx(sum(given) / 2)
        else:
            assert (low, high) == pytest.approx(expected)

    # A later artist: the limits kept
    ax.plot([5], [5])
    fig.canvas.draw()
    assert (ax.get_xlim(), ax.get_ylim()) == ((x0, x1), (y0, y1))
    plt.close(fig)


class FakeMarimo(SimpleNamespace):
    """The parts of marimo used by show_fig."""

    def __init__(self, in_notebook):
        outputs = []
        super().__init__(
            outputs=outputs,
            running_in_notebook=lambda: in_notebook,
            output=SimpleNamespace(append=outputs.append),
            mpl=SimpleNamespace(interactive=lambda fig: FakeHtml(fig)),
        )


class FakeHtml(SimpleNamespace):
    """Output of marimo.mpl.interactive."""

    def __init__(self, fig):
        super().__init__(fig=fig)

    def _mime_(self):
        return ("text/html", "interactive")


def test_show_fig_window(monkeypatch):
    """Outside a marimo notebook: the window of the figure."""
    fig = plt.figure()
    shown = []
    monkeypatch.setattr(fig, "show", lambda: shown.append(fig))
    monkeypatch.setitem(sys.modules, "marimo", FakeMarimo(in_notebook=False))
    show_fig(fig)
    assert shown == [fig]
    plt.close(fig)


def test_show_fig_marimo(monkeypatch):
    """In a marimo notebook: the interactive viewer, for the figures ending a cell too."""
    marimo = FakeMarimo(in_notebook=True)
    monkeypatch.setitem(sys.modules, "marimo", marimo)
    monkeypatch.setattr(
        Artist, "_mime_", lambda artist: ("image/png", ""), raising=False
    )
    fig, ax = plt.subplots()
    monkeypatch.setattr(fig, "show", lambda: pytest.fail("no window in marimo"))
    show_fig(fig)
    assert [output.fig for output in marimo.outputs] == [fig]
    assert ax._mime_() == ("text/html", "interactive")  # In place of the static image
    show_fig(fig)  # Set once
    assert len(marimo.outputs) == 2
    plt.close(fig)
