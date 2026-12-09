"""ClassTreeWidget: the tree of the classes and their description."""

from pyleecan.gui.widgets.class_tree_widget import ClassTreeWidget


def test_class_tree(qapp):
    """The class selected and its package shown."""
    tree = ClassTreeWidget(keys=["Slot"])
    tree.treeView.setCurrentIndex(tree.model.index(0, 0))
    assert tree.getSelectedClass() == "Slot"
    assert "Package: slot" in tree.text.text()
