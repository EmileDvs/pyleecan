"""WTreeEdit: the tree of the fields of an object."""

from PySide6.QtCore import QModelIndex

from pyleecan import load_machine
from pyleecan.gui.widgets.w_tree_edit.w_tree_edit import WTreeEdit


def test_tree_edit(qapp):
    """Each field of the machine is a child of the root; a new object to save."""
    machine = load_machine("Toyota_Prius")
    tree = WTreeEdit(machine)
    model = tree.treeView.model()
    root = model.index(0, 0, QModelIndex())
    assert model.rowCount(QModelIndex()) == 1
    assert model.rowCount(root) > 0
    for row in range(model.rowCount(root)):
        index = model.index(row, 0, root)
        assert model.parent(index) == root
        tree.treeView.setCurrentIndex(index)
    tree.update_widget(machine.model_copy(deep=True))
    assert tree.is_save_needed
