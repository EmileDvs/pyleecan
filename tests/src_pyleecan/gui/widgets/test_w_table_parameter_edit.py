"""WTableParameterEdit: the table of the parameters of an object."""

from PySide6.QtCore import Qt

from pyleecan import load_machine
from pyleecan.gui.widgets.w_table_parameter_edit.w_table_parameter_edit import (
    WTableParameterEdit,
)


def test_parameter_edit(qapp):
    """A value edited in the table is set in the object."""
    slot = load_machine("Toyota_Prius").stator.slot
    widget = WTableParameterEdit(slot)
    model = widget._model
    row = [model.index(i, 0).data() for i in range(model.rowCount())].index("Zs")
    columns = [model.headerData(j, Qt.Orientation.Horizontal) for j in range(4)]

    # Set the value with the default role, as in Qt (it was required)
    index = model.index(row, columns.index("value"))
    assert model.setData(index, "36")
    assert slot.Zs == 36
