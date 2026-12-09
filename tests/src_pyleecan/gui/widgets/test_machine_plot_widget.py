"""MachinePlotWidget: the plot of the machine of the design window."""

from pyleecan import load_machine
from pyleecan.gui.widgets.machine_plot_widget import MachinePlotWidget


def test_machine_plot(qapp):
    """The machine of the window is drawn."""

    class Window:
        class DesignWidget:
            pass

    Window.DesignWidget.machine = load_machine("Toyota_Prius")
    widget = MachinePlotWidget(Window)
    widget.update_widget()
    assert len(widget.axes.patches) > 10
