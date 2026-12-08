"""Draw the schematics of the slots, holes, ventilations and bores of the GUI (MachineSetup of the resources).

    uv run python tools/gui/draw_slot_schematics.py            # the images of the GUI, in their resource folder
    uv run python tools/gui/draw_slot_schematics.py <folder>   # every image (and the points), in a folder

Each image is drawn with the default dimensions of its class (`plot_schematics(is_default=...)`); the name says
the active surface (`_empty`, `_wind`, `_wedge_full`, `_wedge_type_1`, `_mag`, `_key`), the lamination
(`_int_rotor`, `_ext_stator`) and the variant of the method (`_constant_tooth`, `_radial`, `_top_flat`); the
`_point` images label the points (for the developers, not in the GUI).
Then compile the resources: uv run python tools/gui/compile_ui.py --resources
"""

import sys
from collections.abc import Callable
from pathlib import Path

import matplotlib.pyplot as plt

from pyleecan._core.incomplete import incomplete_object
from pyleecan.machine.bore_flower import BoreFlower
from pyleecan.machine.bore_sine_pole import BoreSinePole
from pyleecan.slot.hole_m50 import HoleM50
from pyleecan.slot.hole_m51 import HoleM51
from pyleecan.slot.hole_m52 import HoleM52
from pyleecan.slot.hole_m52r import HoleM52R
from pyleecan.slot.hole_m53 import HoleM53
from pyleecan.slot.hole_m54 import HoleM54
from pyleecan.slot.hole_m57 import HoleM57
from pyleecan.slot.hole_m58 import HoleM58
from pyleecan.slot.hole_m60 import HoleM60
from pyleecan.slot.hole_m61 import HoleM61
from pyleecan.slot.hole_m62 import HoleM62
from pyleecan.slot.hole_m63 import HoleM63
from pyleecan.slot.hole_m_lsrpm import HoleMLSRPM
from pyleecan.slot.slot_circ import SlotCirc
from pyleecan.slot.slot_m10 import SlotM10
from pyleecan.slot.slot_m11 import SlotM11
from pyleecan.slot.slot_m12 import SlotM12
from pyleecan.slot.slot_m13 import SlotM13
from pyleecan.slot.slot_m14 import SlotM14
from pyleecan.slot.slot_m15 import SlotM15
from pyleecan.slot.slot_m16 import SlotM16
from pyleecan.slot.slot_m17 import SlotM17
from pyleecan.slot.slot_m18 import SlotM18
from pyleecan.slot.slot_m19 import SlotM19
from pyleecan.slot.slot_w10 import SlotW10
from pyleecan.slot.slot_w11 import SlotW11
from pyleecan.slot.slot_w11_2 import SlotW11_2
from pyleecan.slot.slot_w12 import SlotW12
from pyleecan.slot.slot_w13 import SlotW13
from pyleecan.slot.slot_w14 import SlotW14
from pyleecan.slot.slot_w15 import SlotW15
from pyleecan.slot.slot_w16 import SlotW16
from pyleecan.slot.slot_w21 import SlotW21
from pyleecan.slot.slot_w22 import SlotW22
from pyleecan.slot.slot_w23 import SlotW23
from pyleecan.slot.slot_w24 import SlotW24
from pyleecan.slot.slot_w25 import SlotW25
from pyleecan.slot.slot_w26 import SlotW26
from pyleecan.slot.slot_w27 import SlotW27
from pyleecan.slot.slot_w28 import SlotW28
from pyleecan.slot.slot_w29 import SlotW29
from pyleecan.slot.slot_w30 import SlotW30
from pyleecan.slot.slot_w60 import SlotW60
from pyleecan.slot.slot_w61 import SlotW61
from pyleecan.slot.slot_w62 import SlotW62
from pyleecan.slot.slot_w63 import SlotW63
from pyleecan.slot.slot_w_lsrpm import SlotWLSRPM
from pyleecan.slot.ventilation_circ import VentilationCirc
from pyleecan.slot.ventilation_polar import VentilationPolar
from pyleecan.slot.ventilation_trap import VentilationTrap

RESOURCES = (
    Path(__file__).resolve().parents[2]
    / "src/pyleecan/gui/resources/images/MachineSetup"
)
"""Folder of the images of the setup pages in the resources of the GUI"""

ACTIVE = {0: "empty", 1: "wind", 2: "mag", 3: "wedge_full", 4: "wedge_type_1", 5: "key"}
"""Name of the active surface drawn (type_add_active of plot_schematics)"""

VARIANTS = {
    "plot_schematics_constant_tooth": "_constant_tooth",
    "plot_schematics_radial": "_radial",
    "plot_schematics_top_flat": "_top_flat",
}
"""End of the name of the images drawn by a variant of plot_schematics"""

MAGNET_SLOTS = (
    SlotM10,
    SlotM11,
    SlotM12,
    SlotM13,
    SlotM14,
    SlotM15,
    SlotM16,
    SlotM17,
    SlotM18,
    SlotM19,
)
"""Slots of magnets: drawn with their magnet, on an internal rotor"""

WINDING_SLOTS = (
    SlotW10,
    SlotW11,
    SlotW11_2,
    SlotW12,
    SlotW13,
    SlotW14,
    SlotW15,
    SlotW16,
    SlotW21,
    SlotW22,
    SlotW23,
    SlotW24,
    SlotW25,
    SlotW26,
    SlotW27,
    SlotW28,
    SlotW29,
    SlotW30,
    SlotW60,
    SlotW61,
    SlotW62,
    SlotW63,
    SlotWLSRPM,
)
"""Slots of windings: drawn with their winding, then with a wedge"""

HOLES = (
    HoleM50,
    HoleM51,
    HoleM52,
    HoleM52R,
    HoleM53,
    HoleM54,
    HoleM57,
    HoleM58,
    HoleMLSRPM,
    VentilationCirc,
    VentilationPolar,
    VentilationTrap,
    HoleM60,
    HoleM61,
    HoleM62,
    HoleM63,
)
"""Holes and ventilations: drawn with their magnets"""

INCOMPLETE = (SlotW11, SlotW11_2, SlotW23, HoleM60, HoleM61, HoleM62, HoleM63)
"""Classes with fields without default: drawn from the default values of plot_schematics"""


def default_object(cls: type):
    """Object of the class with its default values (the fields without default left empty)."""
    return incomplete_object(cls) if cls in INCOMPLETE else cls()


def drawings() -> dict[str, Callable[[str], None]]:
    """Every image: its file name, the function drawing it in a file."""
    result = {}

    # Add the drawing of an object, its active surface, its lamination and its variant
    def add(
        cls,
        type_add_active,
        is_default=True,
        method="plot_schematics",
        name=None,
        **kwargs,
    ):
        plot = getattr(default_object(cls), method)
        if name is None:
            lam = plot(is_return_default=True, is_default=is_default)
            name = f"{cls.__name__}_{ACTIVE[type_add_active]}"
            name += "_int" if lam.is_internal else "_ext"
            name += "_stator" if lam.is_stator else "_rotor"
            name += VARIANTS.get(method, "") + ".png"
        result[name] = lambda path: plot(
            is_default=is_default,
            is_add_point_label=False,
            is_add_schematics=True,
            is_add_main_line=True,
            type_add_active=type_add_active,
            save_path=path,
            is_show_fig=False,
            **kwargs,
        )

    # Slots of magnets, slots of windings (with a wedge), holes: with and without the active surface
    for cls in MAGNET_SLOTS:
        add(cls, 2)
        add(cls, 0)
    for cls in WINDING_SLOTS:
        for type_add_active in (1, 3, 0):
            add(cls, type_add_active)
    for cls in (SlotW14, SlotW29):
        add(cls, 4)
    for cls in (SlotW11, SlotW11_2, SlotW23):
        for type_add_active in (1, 3, 0):
            add(cls, type_add_active, method="plot_schematics_constant_tooth")
    for cls in HOLES:
        add(cls, 2)
        add(cls, 0)
    add(HoleM62, 2, method="plot_schematics_radial")
    add(HoleM62, 0, method="plot_schematics_radial")
    add(HoleM63, 2, method="plot_schematics_top_flat")
    add(HoleM63, 0, method="plot_schematics_top_flat")

    # Slots drawn on an external stator too, the notches with a key
    for cls in (SlotCirc, SlotM10, SlotM11, SlotM19):
        add(cls, 0, is_default=2)
    add(SlotCirc, 0)
    for cls in (SlotM10, SlotM11):
        add(cls, 5)
        add(cls, 5, is_default=2)

    # SlotCirc with H0 measured from the bore (old definition)
    add(
        SlotCirc,
        0,
        name="SlotCirc_empty_int_rot_old.png",
        is_enforce_default_H0_bore=False,
    )
    add(
        SlotCirc,
        0,
        is_default=2,
        name="SlotCirc_empty_ext_sta_old.png",
        is_enforce_default_H0_bore=False,
    )

    # Points of each shape (not in the GUI)
    for cls in MAGNET_SLOTS + (SlotCirc,) + WINDING_SLOTS + HOLES:
        result[f"{cls.__name__}_point.png"] = point_drawing(cls)

    # Bores
    for name, bore in (
        ("BoreFlower", BoreFlower()),
        ("BoreSinePole", BoreSinePole(delta_q=50e-3)),
    ):
        result[f"{name}.png"] = bore_drawing(bore)
    return result


def bore_drawing(bore) -> Callable[[str], None]:
    """Function drawing the schematics of a bore in a file."""
    return lambda path: bore.plot_schematics(
        is_default=True,
        is_add_schematics=True,
        is_add_main_line=True,
        save_path=path,
        is_show_fig=False,
    )


def point_drawing(cls: type) -> Callable[[str], None]:
    """Function drawing the points of a shape (default dimensions) in a file."""
    obj = default_object(cls)
    return lambda path: obj.plot_schematics(
        is_default=True,
        is_add_point_label=True,
        is_add_schematics=False,
        is_add_main_line=True,
        type_add_active=0,
        save_path=path,
        is_show_fig=False,
    )


def main(folder: str | Path | None = None) -> list[Path]:
    """Draw the images.

    Every one in the folder, or, without folder, the ones of the GUI in their resource folder; their paths.
    """
    # Folder of each image: the given one, or the resource folder of the image of the same name
    if folder is None:
        targets = {path.name: path for path in RESOURCES.rglob("*.png")}
    else:
        targets = {}
    paths = []
    for name, draw in drawings().items():
        path = Path(folder) / name if folder is not None else targets.get(name)
        if path is None:  # Not an image of the GUI
            continue
        draw(str(path))
        plt.close("all")
        paths.append(path)
    return paths


if __name__ == "__main__":
    import matplotlib

    matplotlib.use("Agg")
    for path in main(*sys.argv[1:]):
        print(path)
