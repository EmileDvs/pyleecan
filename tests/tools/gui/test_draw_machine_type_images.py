"""Images of the machine types of the GUI (tools/gui/draw_machine_type_images.py)."""

import sys

import matplotlib.pyplot as plt

from tests.data import REPO_DIR

sys.path.insert(0, str(REPO_DIR / "tools" / "gui"))

from draw_machine_type_images import FOLDER, main


def test_draw(tmp_path):
    """Each image of the resources is drawn, with its name; no figure left open."""
    paths = main(tmp_path)
    names = {path.name for path in tmp_path.iterdir()}
    assert len(paths) == len(names) == 5
    assert names == {path.name for path in FOLDER.glob("machine_*.png")}
    assert plt.get_fignums() == []
