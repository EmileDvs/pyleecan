"""Schematics of the slots, holes, ventilations and bores of the GUI (tools/gui/draw_slot_schematics.py)."""

import sys

import matplotlib.pyplot as plt
import pytest

from tests.data import REPO_DIR

sys.path.insert(0, str(REPO_DIR / "tools" / "gui"))

from draw_slot_schematics import RESOURCES, drawings, main

DRAWINGS = drawings()
"""Every image: its file name, its drawing"""


def test_resources():
    """Each schematics of the resources is drawn (the points apart, not in the GUI)."""
    prefixes = ("Slot", "Hole", "Ventilation", "Bore")
    resources = {
        path.name for path in RESOURCES.rglob("*.png") if path.name.startswith(prefixes)
    }
    assert resources <= set(DRAWINGS)
    assert len(DRAWINGS) == 199
    assert sum(name.endswith("_point.png") for name in DRAWINGS) == 50


@pytest.mark.parametrize("name", DRAWINGS)
def test_draw(name, tmp_path):
    """The image is drawn in its file; no figure left open."""
    DRAWINGS[name](str(tmp_path / name))
    plt.close("all")
    assert (tmp_path / name).stat().st_size > 0


def test_main(tmp_path, monkeypatch):
    """Without folder, only the images of the GUI, in their resource folder."""
    resources = tmp_path / "MachineSetup"
    (resources / "WSlot").mkdir(parents=True)
    (resources / "WSlot" / "SlotW10_wind_ext_stator.png").write_bytes(b"")
    monkeypatch.setattr(sys.modules["draw_slot_schematics"], "RESOURCES", resources)
    monkeypatch.setattr(
        sys.modules["draw_slot_schematics"],
        "drawings",
        lambda: {
            name: DRAWINGS[name]
            for name in ("SlotW10_wind_ext_stator.png", "SlotW10_point.png")
        },
    )
    assert main() == [resources / "WSlot" / "SlotW10_wind_ext_stator.png"]
    assert (resources / "WSlot" / "SlotW10_wind_ext_stator.png").stat().st_size > 0
    assert main(tmp_path) == [
        tmp_path / "SlotW10_wind_ext_stator.png",
        tmp_path / "SlotW10_point.png",
    ]
