"""Migration tool v1 -> v2 (tools/migration/pyleecan_migration)."""

import ast
import json
import sys

import pytest

from tests.data import REPO_DIR

ROOT = REPO_DIR
sys.path.insert(0, str(ROOT / "tools" / "migration"))

from pyleecan_migration import __main__ as command  # noqa: E402
from pyleecan_migration.convert import (  # noqa: E402
    MigrationMap,
    convert_notebook,
    convert_source,
)
from pyleecan_migration.to_marimo import marimo_pitfalls  # noqa: E402

MAP = MigrationMap()


def convert(source):
    return convert_source(source, MAP)


@pytest.mark.parametrize(
    "source, expected",
    [
        # Imports
        (
            "from pyleecan.Classes.SlotW11 import SlotW11\n",
            "from pyleecan.slot import SlotW11\n",
        ),
        (
            "from SciDataTool import DataTime, Norm_ref\nNorm_ref(1)\n",
            "from pyleecan.scidatatool import DataTime, NormRef\nNormRef(ref=1)\n",
        ),
        (
            "from pyleecan.Functions.load import load as load_machine\n",
            "from pyleecan import load as load_machine\n",
        ),
        (
            "from pyleecan.Methods.Slot.Slot import SlotCheckError\n",
            "from pyleecan.errors import SlotCheckError\n",
        ),
        (
            # Misspelled error of v1 renamed: the import and the uses
            "from pyleecan.Methods.Slot.SlotW16 import S16OutterError\nraise S16OutterError()\n",
            "from pyleecan.errors import S16OuterError\nraise S16OuterError()\n",
        ),
        (
            "def f():\n    from pyleecan.Classes.Arc1 import Arc1\n    return Arc1()\n",
            "def f():\n    from pyleecan.geometry import Arc1\n    return Arc1()\n",
        ),
        (
            "from pyleecan.Classes.import_all import *\nslot = SlotW11(Zs=3)\n",
            "from pyleecan.slot import SlotW11\nslot = SlotW11(Zs=3)\n",
        ),
        (
            "from pyleecan.GUI.Tools.FloatEdit import FloatEdit\n",
            "from pyleecan.gui.widgets.float_edit import FloatEdit\n",
        ),
        # Library
        (
            "import os\nfrom pyleecan.definitions import DATA_DIR\n"
            "a = os.path.join(DATA_DIR, 'Machine', 'A.json')\n"
            'b = join(DATA_DIR, "Material")\nc = join(x, "Machine")\n',
            "from pyleecan import library_path\nimport os\n"
            "from pyleecan.definitions import DATA_DIR\n"
            "a = library_path('machine', 'A.json')\n"
            'b = join(DATA_DIR, "material")\nc = join(x, "Machine")\n',
        ),
        # Constructors
        (
            "from pyleecan.Classes.Segment import Segment\ns = Segment(0, 1j)  # line\n",
            "from pyleecan.geometry import Segment\ns = Segment(begin=0, end=1j)  # line\n",
        ),
        (
            "from pyleecan.Classes.Segment import Segment\ns = Segment(init_dict=d)\n",
            "from pyleecan import load\nfrom pyleecan.geometry import Segment\ns = load(d)\n",
        ),
        (
            "from pyleecan.Classes.Lamination import Lamination\n"
            "s = Lamination(init_dict=m.rotor.as_dict())\n",
            "from pyleecan.machine import Lamination\n"
            "s = Lamination.from_object(m.rotor)\n",
        ),
        (
            "from pyleecan.Classes.Simu1 import Simu1\n"
            "simu = Simu1()\nother = simu.copy()\nhole = lam.hole[0].copy()\n",
            "from pyleecan.simulation import Simu1\n"
            "simu = Simu1()\nother = simu.model_copy(deep=True)\n"
            "hole = lam.hole[0].model_copy(deep=True)\n",
        ),
        # Functions that are methods
        (
            "from pyleecan.Functions.Winding.reverse_wind_mat import reverse_wind_mat\n"
            "w = reverse_wind_mat(m)\n",
            "from pyleecan.machine import Winding\nw = Winding.reverse_wind_mat(m)\n",
        ),
        (
            "from pyleecan.Functions.MeshSolution.get_area import get_area\nx = 1\n"
            "a = get_area(sol.mesh, label)\n",
            "x = 1\na = sol.mesh.get_area(label)\n",
        ),
        (  # The object is not the first argument
            "from pyleecan.Functions.FEMM.draw_FEMM_lamination import "
            "draw_FEMM_lamination\n"
            "draw_FEMM_lamination(a, b, c, femm)\n",
            "femm.draw_lamination(a, b, c)\n",
        ),
        (
            "from pyleecan.Functions.Electrical.dqh_transformation import n2dqh_DataTime\n"
            "d = n2dqh_DataTime(data, phase_dir=1)\n",
            "from pyleecan.scidatatool import DataTime\n"
            "d = DataTime.n2dqh(data, phase_dir=1)\n",
        ),
        # Containers
        (
            "import pyleecan\ns = machine.stator.slot.comp_surface()\n",
            "import pyleecan\ns = machine.stator.slot.comp_surface(lam=machine.stator)\n",
        ),
        (
            "import pyleecan\ns = lam.hole[0].comp_surface()\n",
            "import pyleecan\ns = lam.hole[0].comp_surface(lam=lam)\n",
        ),
        (
            "import pyleecan\na, z = m.rotor.skew.comp_pattern()\n",
            "import pyleecan\na, z = m.rotor.skew.comp_pattern(lam=m.rotor, machine=m)\n",
        ),
        (
            "from pyleecan.Classes.Slot import Slot\ns = Slot.comp_surface(lam.slot, Ndisc=3)\n",
            "from pyleecan.slot import Slot\ns = Slot.comp_surface(lam.slot, Ndisc=3, lam=lam)\n",
        ),
        # Strings
        (
            'p = "pyleecan.Functions.load.load"\n',
            'p = "pyleecan.load"\n',
        ),
        # needed of the drafts of v2 (removed)
        (
            "from pyleecan._core.check import needed\n"
            "import pyleecan\n"
            'w = needed(lam.winding, "winding").needed_conductor()\n'
            'x = needed(needed(lam.slot, "slot").W0, "W0") + needed(a + b, "sum")\n'
            "p, op = lam.needed_pole_pair_number(), out.elec.needed_OP()\n",
            "import pyleecan\n"
            "w = lam.winding.conductor\n"
            "x = lam.slot.W0 + (a + b)\n"
            "p, op = lam.get_pole_pair_number(), out.elec.OP\n",
        ),
        (
            "from pyleecan._core.check import needed, check_var\n"
            'def f(lam):\n    return needed(lam.slot,\n                  "slot")\n',
            "from pyleecan._core.check import check_var\n"
            "def f(lam):\n    return lam.slot\n",
        ),
        # Structural model renamed mechanics: the field of a known simulation
        (
            "from pyleecan.Classes.Simu1 import Simu1\n"
            "simu = Simu1(name='a', struct=None)\nsimu.struct = None\n",
            "from pyleecan.simulation import Simu1\n"
            "simu = Simu1(name='a', mech=None)\nsimu.mech = None\n",
        ),
        # Names of the losses: the keys of the loss models, the losses of an output, the overall losses
        (
            "from pyleecan.Classes.LossModelJoule import LossModelJoule\n"
            "models = {'joule': LossModelJoule(), \"stator core\": core, 'magnets': m}\n",
            "from pyleecan.loss import LossModelJoule\n"
            "models = {'stator joule': LossModelJoule(), \"stator core\": core, 'rotor magnets': m}\n",
        ),
        (
            "import pyleecan\nx = out.loss.loss_dict['magnets'].scalar_value\n"
            "y = out.loss.loss_dict[\"overall\"].scalar_value\nz = out.loss['overall']\n"
            "other = {'joule': 1}\n",
            "import pyleecan\nx = out.loss.loss_dict['rotor magnets'].scalar_value\n"
            "y = out.loss.overall.scalar_value\nz = out.loss.overall\n"
            "other = {'joule': 1}\n",
        ),
        # Method renamed: comp_loss_freq is comp_loss
        (
            "import pyleecan\nP, coeff, f = model.comp_loss_freq(Tsta=20, Trot=20, output=out)\n",
            "import pyleecan\nP, coeff, f = model.comp_loss(Tsta=20, Trot=20, output=out)\n",
        ),
        # PySide2 (the GUI of v1) becomes PySide6
        ("from PySide2.QtWidgets import *\n", "from PySide6.QtWidgets import *\n"),
        ("import PySide2.QtCore\n", "import PySide6.QtCore\n"),
        # Nothing to do
        (
            "import numpy as np\nx = np.array([1])\n",
            "import numpy as np\nx = np.array([1])\n",
        ),
    ],
)
def test_convert(source, expected):
    converted, report = convert(source)
    assert converted == expected
    assert report.todo == []
    assert convert(expected)[0] == expected  # A second run changes nothing


@pytest.mark.parametrize(
    "source, kind",
    [
        (
            "from pyleecan.Classes.SlotW11 import SlotW11\nlam = SlotW11().parent\n",
            "parent",
        ),
        (
            "from pyleecan.Classes.SlotW11 import SlotW11\ns = SlotW11()\ns.comp_surface()\n",
            "container",
        ),
        ("import pyleecan\ndef f(slot):\n    return slot.comp_surface()\n", "maybe"),
        ("from pyleecan.Functions.copy import copy\n", "removed"),
        # Removed or renamed during v1 (before 1.5.2): what replaced them
        ("from pyleecan.Classes.PointMat import PointMat\n", "removed"),
        ("from pyleecan.Classes.WindingDW1L import WindingDW1L\n", "removed"),
        ("from pyleecan.Classes.FluxLinkFEMM import FluxLinkFEMM\n", "removed"),
        ("from pyleecan.Functions.Plot.plot_A_2D import plot_A_2D\n", "removed"),
        ("from pyleecan.Classes.Unknown import Unknown\n", "import"),
        ("from pyleecan.Classes.Arc1 import Arc1\na = Arc1(*args)\n", "constructor"),
        ("import pyleecan\nload('old.pkl')\n", "file"),
        ("import pyleecan.Classes.Arc1\n", "import"),
        # Structural model: StressElmer in a Mechanics; struct of an unknown object
        (
            "from pyleecan.Classes.StructElmer import StructElmer\ns = StructElmer()\n",
            "constructor",
        ),
        ("import pyleecan\nprint(out.struct.meshsolution)\n", "attribute"),
        # Method replaced by another computation
        ("import pyleecan\narea, ref, ind = out.mag.get_demag(Hmax=-6e5)\n", "removed"),
        # Same code, another meaning in v2: an initial rotor angle of 0, the groups of plot_contour
        ("import pyleecan\nInputCurrent(angle_rotor_initial=0)\n", "behaviour"),
        ("import pyleecan\nsimu.input.angle_rotor_initial = 0\n", "behaviour"),
        (
            "import pyleecan\nms.plot_contour(label='B', group_names='stator core')\n",
            "behaviour",
        ),
    ],
)
def test_reported(source, kind):
    converted, report = convert(source)
    assert kind in {item["kind"] for item in report.todo}
    ast.parse(converted)


def test_reported_file():
    """What to do with a .pkl or .h5 file named in the code."""
    report = convert("import pyleecan\nload('a.pkl')\nload('b.h5')\n")[1]
    messages = [item["message"] for item in report.todo]
    assert messages[0] == "a.pkl: does not load in v2: save it again as .json with v1"
    assert messages[1] == "b.h5: convert it (pyleecan-migrate files) and load the .json"


def test_notebook():
    notebook = {
        "cells": [
            {"cell_type": "markdown", "source": ["# Title"]},
            {
                "cell_type": "code",
                "source": [
                    "%matplotlib inline\n",
                    "from pyleecan.Functions.load import load",
                ],
            },
            {"cell_type": "code", "source": ["m.stator.slot.comp_surface()"]},
        ]
    }
    text, _ = convert_notebook(json.dumps(notebook), MAP)
    cells = json.loads(text)["cells"]
    assert cells[0] == notebook["cells"][0]
    assert (
        "".join(cells[1]["source"]) == "%matplotlib inline\nfrom pyleecan import load"
    )
    assert "".join(cells[2]["source"]) == "m.stator.slot.comp_surface(lam=m.stator)"


def test_command(tmp_path, capsys):
    path = tmp_path / "script.py"
    path.write_text("from pyleecan.Functions.load import load\n")
    assert command.main([str(tmp_path)]) == 0
    assert (
        path.read_text() == "from pyleecan.Functions.load import load\n"
    )  # Not written
    assert command.main([str(tmp_path), "--write"]) == 0
    assert path.read_text() == "from pyleecan import load\n"
    assert command.main(["--lookup", "pyleecan.Functions.load"]) == 0
    assert "pyleecan:load" in capsys.readouterr().out


def test_h5_file(tmp_path, capsys):
    """A file as v1 wrote it: texts in bytes, "NoneValue", lists item by item."""
    h5py = pytest.importorskip("h5py")
    import numpy as np

    from pyleecan import load

    path = tmp_path / "matrix.h5"
    with h5py.File(path, "w") as file:
        file["__class__"] = np.bytes_("DataTime")
        file["__version__"] = np.bytes_("pyleecan_1.5.2")
        file["name"] = np.bytes_("field")
        file["symbol"] = "NoneValue"
        file["values"] = np.where(np.arange(2000) % 7, 1.5, np.nan)
        axes = file.create_group("axes")
        axes.attrs["length_list"] = 1
        axis = axes.create_group("list_0")
        axis["__class__"] = np.bytes_("Data1D")
        axis["name"] = np.bytes_("time")
        axis["values"] = np.linspace(0, 1, 2000)
        axis["is_components"] = False
        file.create_group("normalizations")
    assert command.main(["files", str(tmp_path)]) == 0
    data = load((tmp_path / "matrix.json").as_posix())
    assert type(data).__name__ == "DataTime" and data.name == "field"
    expected = np.where(np.arange(2000) % 7, 1.5, np.nan)
    assert np.array_equal(data.values, expected, equal_nan=True)
    assert np.array_equal(data.axes[0].values, np.linspace(0, 1, 2000))
    assert data.axes[0].is_components is False
    assert command.main(["files", str(tmp_path)]) == 1  # Not overwritten


def test_diff_crlf(tmp_path, capsys):
    """A file with Windows line ends: one line of the diff per line."""
    source = b"from pyleecan.Functions.load import load\r\nx = 1\r\n"
    (tmp_path / "script.py").write_bytes(source)
    assert command.main([str(tmp_path), "--diff"]) == 0
    out = capsys.readouterr().out
    assert (
        "-from pyleecan.Functions.load import load\n+from pyleecan import load\n" in out
    )
    assert "\r" not in out


MARIMO_NOTEBOOK = '''import marimo

app = marimo.App()


@app.cell
def _():
    from pyleecan.machine import LamSlotWind

    stator = LamSlotWind()
    holes = []
    return holes, stator


@app.cell
def _(holes, stator):
    stator.slot = None
    holes.append(1)
    total = len(holes)
    return


@app.cell
def _():
    # magic command not supported in marimo; please file an issue to add support
    # %run -m pyleecan
    return


app._unparsable_cell(
    r"""
    !pip install pyleecan
    """,
    name="_",
)
'''
"""A marimo notebook converted from Jupyter: objects completed in another cell, a magic, an unparsable cell"""


def test_marimo_pitfalls():
    """What marimo runs differently: the objects of another cell modified, the magics, the cells not parsed."""
    items = marimo_pitfalls(MARIMO_NOTEBOOK)
    lines = MARIMO_NOTEBOOK.splitlines()
    assert [lines[item["line"] - 1].strip() for item in items] == [
        "stator.slot = None",
        "holes.append(1)",
        "# %run -m pyleecan",
        "app._unparsable_cell(",
    ]
    assert items[0]["message"].startswith("stator is made in another cell")
    assert items[1]["message"].startswith("holes is made in another cell")
    assert items[2]["message"] == "IPython magic, not run by marimo: %run -m pyleecan"
    assert {item["kind"] for item in items} == {"marimo"}


def test_marimo_command(tmp_path, capsys):
    """A Jupyter notebook of v1 written as a marimo notebook of v2, what is left reported."""
    pytest.importorskip("marimo")

    # Write a notebook of v1: a load, then its machine renamed in another cell
    def code(*source):
        return {
            "cell_type": "code",
            "metadata": {},
            "execution_count": None,
            "outputs": [],
            "source": list(source),
        }

    notebook = {
        "cells": [
            {"cell_type": "markdown", "metadata": {}, "source": ["# Title"]},
            code(
                "from pyleecan.Functions.load import load\n", "machine = load('m.json')"
            ),
            code("machine.name = 'other'"),
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    path = tmp_path / "study.ipynb"
    path.write_text(json.dumps(notebook), encoding="utf-8")

    # Convert it: the code of v2 in a marimo notebook, the cell modifying the machine reported
    assert command.main(["marimo", str(path), "--output", str(tmp_path / "out")]) == 0
    written = (tmp_path / "out" / "study.py").read_text(encoding="utf-8")
    assert "from pyleecan import load" in written
    assert "@app.cell" in written
    assert "machine is made in another cell" in capsys.readouterr().out
