"""Draw the images of the machine types of the GUI (MachineSetup/MachineType of the resources).

    uv run python tools/gui/draw_machine_type_images.py            # in the resources of the GUI
    uv run python tools/gui/draw_machine_type_images.py <folder>   # elsewhere

Then compile the resources: uv run python tools/gui/compile_ui.py --resources
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

from pyleecan import load_machine
from pyleecan.scidatatool.plot.figure import init_fig

MACHINES = {
    "SCIM": "Railway_Traction",
    "IPMSM": "Toyota_Prius",
    "SynRM": "SynRM_001",
    "SPMSM": "Benchmark",
    "LSPM": "LSPM_001",
}
"""Library machine drawn for each machine type"""

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "src/pyleecan/gui/resources/images/MachineSetup/MachineType"
)
"""Folder of the images in the resources of the GUI"""


def draw(machine_type: str, folder: str | Path) -> Path:
    """Draw the machine of a type, without title, legend nor axes; the path of the image."""
    machine = load_machine(MACHINES[machine_type])
    fig, ax, _, _ = init_fig(shape="square")
    machine.plot(fig=fig, ax=ax, is_show_fig=False)

    # Clean the axes: the stator in a square
    ax.set_title("")
    W = machine.stator.Rext * 1.05
    ax.set_xlim(-W, W)
    ax.set_ylim(-W, W)
    ax.get_legend().remove()
    ax.set_axis_off()

    # Save the image
    path = Path(folder) / f"machine_{machine_type}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main(folder: str | Path = FOLDER) -> list[Path]:
    """Draw every image in the folder; their paths."""
    return [draw(machine_type, folder) for machine_type in MACHINES]


if __name__ == "__main__":
    import matplotlib

    matplotlib.use("Agg")
    for path in main(*sys.argv[1:]):
        print(path)
