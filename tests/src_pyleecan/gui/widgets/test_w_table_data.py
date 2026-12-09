"""WTableData: the model of a table of values, array or list."""

import numpy as np

from pyleecan.gui.widgets.w_table_data.w_table_data import WTableData


def test_table_models(qapp):
    """A value edited in the table is set in the array or list."""
    table = WTableData(np.zeros((2, 2)), editable=True)
    model = table.data_model
    assert (model.rowCount(), model.columnCount()) == (2, 2)
    assert model.setData(model.index(0, 1), "3")
    assert table.data[0, 1] == 3

    table = WTableData([[1, 2], [3, 4]], editable=True)
    model = table.data_model
    assert (model.rowCount(), model.columnCount()) == (2, 2)
    assert model.setData(model.index(1, 0), "5")
    assert table.data == [[1, 2], [5, 4]]
