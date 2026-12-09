"""WImportExcel: the columns of an Excel file, and the file closed."""

from os.path import join

import pandas
import pytest

from pyleecan.gui.widgets.w_import.w_import_excel.w_import_excel import WImportExcel
from tests.data import TEST_DATA_DIR


def test_import_excel_without_headers(qapp):
    """Two columns without their names (was an error)."""
    assert WImportExcel(nb_cols=2).c_order.isHidden()
    widget = WImportExcel(nb_cols=2, headers=["B(H)", "H(B)"])
    assert widget.c_order.itemText(1) == "H(B)"


@pytest.mark.parametrize("extension", ["xls", "xlsx"])
def test_excel_file_closed(qapp, tmp_path, monkeypatch, extension):
    """The file of the user is not locked (Windows)."""
    files = []

    class File(pandas.ExcelFile):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            files.append(self)

        def close(self):
            super().close()
            files.remove(self)

    monkeypatch.setattr(pandas, "ExcelFile", File)
    path = join(TEST_DATA_DIR, "test_BH_Import." + extension)
    widget = WImportExcel(load_path=path)
    assert widget.c_sheet.count() > 0
    assert files == []
