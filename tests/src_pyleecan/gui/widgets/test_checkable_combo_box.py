"""CheckableComboBox: the items checked and their data."""

from PySide6.QtCore import Qt

from pyleecan.gui.widgets.checkable_combo_box import CheckableComboBox


def test_checkable_combo_box(qapp):
    """Items without data give their text; one selection at a time."""
    combo = CheckableComboBox(label="L", allowNoSelection=False, singleSelection=True)
    combo.addItems(["a", "b", "c"], [1, 2])  # No data: the text
    assert combo.currentData() == [1]
    combo.items().item(2).setCheckState(Qt.CheckState.Checked)
    assert combo.currentData() == ["c"]
    assert combo.lineEdit().text() == "L: c"
