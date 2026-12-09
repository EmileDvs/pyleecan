import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Migrate files and classes of v1

    Pyleecan v2 has no class generator: its classes are pydantic models written by hand. The migration tool
    `pyleecan-migrate` converts what was written for v1 (see [the migration guide](migration.md)):

    1. the results saved in `.h5` files (`pyleecan-migrate files`);
    2. the classes of a user, written as CSV files and methods for the generator of v1 (`pyleecan-migrate classes`):
       here a look-up table on a grid of currents (`LUTdqGrid`) and a magnetic model reading it (`MagLUT`);
    3. the scripts using them (`pyleecan-migrate`), and the Jupyter notebooks (`pyleecan-migrate marimo`).

    The tool needs neither pyleecan v1 nor v2 (`h5py` for the `.h5` files):

    ```
    uvx --with h5py --from "git+https://github.com/Eomys/pyleecan#subdirectory=tools/migration" pyleecan-migrate --help
    ```

    Here `migrate(...)` runs the tool of this repository with the arguments of the command line, in a temporary
    folder. Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/migration_v1.py`.
    """)
    return


@app.cell
def _(mo):
    import os
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    # The tool of this repository, and a temporary working folder (nothing written in the repository)
    TOOL = mo.notebook_dir().parents[1] / "tools" / "migration"
    work = Path(tempfile.mkdtemp())

    def migrate(*args):
        """Run pyleecan-migrate with its arguments in the working folder; its output."""
        env = {**os.environ, "PYTHONPATH": str(TOOL)}
        command = [sys.executable, "-m", "pyleecan_migration", *args]
        result = subprocess.run(
            command, env=env, capture_output=True, text=True, cwd=work
        )
        return result.stdout + result.stderr

    return Path, migrate, sys, work


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The material of v1

    In a migration these files exist already: a fork of pyleecan with its `ClassesRef` and `Methods` folders, results
    saved in `.h5` files. Here the notebook writes a small example. A class of v1 is a CSV file (one line per property,
    then the package, the mother class and the methods) and a folder of methods, one file per method:
    """)
    return


@app.cell
def _(Path, work):
    # Columns of the CSV files of v1, and their lines of class
    HEADER = "Variable name,Unit,Description (EN),Size,Type,Default value,Minimum value,Maximum value,as_dict Type\n"
    CLASS = ",,,,,,,,\nPackage,Inherit,Methods,Constant Name,Constant Value,Class description,,,\n"

    # Write the two classes (CSV) and their methods
    V1 = {
        "ClassesRef/LUTdqGrid.csv": HEADER
        + "Id,Arms,d-axis RMS current vector,(Nd),ndarray,None,,,\n"
        + "Iq,Arms,q-axis RMS current vector,(Nq),ndarray,None,,,\n"
        + 'Tem_av,Nm,Average torque on the grid,"(Nd, Nq)",ndarray,None,,,\n'
        + "Tem_av_interp,Nm,Interpolant of the average torque,1,scipy.interpolate.RegularGridInterpolator,None,,,\n"
        + CLASS
        + "Output,LUTdq,set_interpolant,VERSION,1,Look Up Table on a rectangular grid of currents,,,\n"
        + ",,comp_torque,,,,,,\n",
        "ClassesRef/MagLUT.csv": HEADER
        + "LUT_enforced,,Look Up Table giving the magnetic quantities,,LUT,None,,,\n"
        + CLASS
        + "Simulation,Magnetics,run,VERSION,1,Magnetic model reading a Look Up Table,,,\n",
        "Methods/Output/LUTdqGrid/set_interpolant.py": "from scipy.interpolate import RegularGridInterpolator\n\n\n"
        "def set_interpolant(self):\n"
        '    """Interpolant of the average torque"""\n'
        "    self.Tem_av_interp = RegularGridInterpolator((self.Id, self.Iq), self.Tem_av)\n",
        "Methods/Output/LUTdqGrid/comp_torque.py": "def comp_torque(self, Id, Iq):\n"
        '    """Average torque at (Id, Iq), interpolated on the grid"""\n'
        "    if self.Tem_av_interp is None:\n"
        "        self.set_interpolant()\n"
        "    return float(self.Tem_av_interp((Id, Iq)))\n",
        "Methods/Simulation/MagLUT/run.py": "def run(self):\n"
        '    """Magnetic quantities read in the Look Up Table"""\n'
        "    simu = self.parent\n"
        "    output = simu.parent\n"
        "    OP = output.elec.OP\n"
        "    output.mag.Tem_av = self.LUT_enforced.comp_torque(OP.Id_ref, OP.Iq_ref)\n"
        '    self.get_logger().info("Torque from the LUT: " + str(output.mag.Tem_av))\n',
    }
    v1_dir = work / "v1"
    for name, text in V1.items():
        path = v1_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    V1["ClassesRef/LUTdqGrid.csv"]
    return (v1_dir,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A table saved by v1 in a `.h5` file, written here with `h5py` as v1 wrote it (texts in bytes, `None` as
    `"NoneValue"`):
    """)
    return


@app.cell
def _(work):
    import h5py
    import numpy as np

    # Write the table of v1: 3 x 3 currents and their torques
    results_dir = work / "results"
    results_dir.mkdir()
    with h5py.File(results_dir / "table.h5", "w") as file:
        file["__class__"] = np.bytes_("LUTdqGrid")
        file["__version__"] = np.bytes_("pyleecan_1.5.2")
        file["Id"] = np.linspace(-100, 0, 3)
        file["Iq"] = np.linspace(0, 100, 3)
        file["Tem_av"] = np.array([[0, 50, 100], [0, 40, 80], [0, 30, 60.0]])
        file["Tem_av_interp"] = "NoneValue"
    return (results_dir,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. `.h5` files to `.json`

    `pyleecan-migrate files` converts the `.h5` files of a folder (or the files given) and writes the `.json` files
    next to them. The `.json` and `.json.gz` files saved by v1 load as they are. The `.json` file is a file of v2, but
    its class is not known yet (it is a class of the user):
    """)
    return


@app.cell
def _(migrate, mo, results_dir):
    from pyleecan import load

    # Convert the .h5 file, then try to load the .json file
    report_files = migrate("files", str(results_dir))
    table_json = results_dir / "table.json"
    try:
        load(table_json)
        load_error = ""
    except Exception as error:  # noqa: BLE001 (the error is shown)
        load_error = f"{type(error).__name__}: {error}"
    mo.md(f"```\n{report_files}\n{load_error}\n```")
    return load, table_json


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. Classes: CSV files and methods to modules

    `pyleecan-migrate classes` writes one module per class in the package `my_classes` (`--output`): the fields with
    their types, units and docstrings, the methods converted as the scripts are, the imports. Give all your classes
    together, they import each other. What it could not do is listed:
    """)
    return


@app.cell
def _(migrate, mo, v1_dir, work):
    # Convert the classes and their methods into the package my_classes
    classes_dir = work / "my_classes"
    report_classes = migrate(
        "classes",
        str(v1_dir / "ClassesRef"),
        "--methods",
        str(v1_dir / "Methods"),
        "--output",
        str(classes_dir),
    )
    mo.md(
        f"```\n{report_classes}\n```\n\n```python\n{(classes_dir / 'lut_dq_grid.py').read_text()}\n```"
    )
    return (classes_dir,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    `LUTdqGrid` needs nothing more: its module is named after the one of `LUTdq` (`lut_dq.py`), the class of v2 it
    starts from; its interpolant (a scipy object) is not saved in a file: `comp_torque` computes it again when missing.

    `MagLUT` read the simulation and its output through `self.parent`: there are no parent links in v2, a method takes
    its containers as arguments. The tool added `output` to `run` and reported the lines to finish. In v2,
    `Magnetics.run(self, *, output)` takes the output, and the logger of an object is `get_logger(obj)`; finished by
    hand:
    """)
    return


@app.cell
def _(classes_dir, mo):
    # Finish the method run of MagLUT by hand
    path_mag = classes_dir / "mag_lut.py"
    source = path_mag.read_text()
    for old, new in [
        ("def run(self, output=None):", "def run(self, *, output):"),
        ("        simu = self.parent\n        output = simu.parent\n", ""),
        ("self.get_logger().info(", "get_logger(self).info("),
        (
            "from pyleecan.magnetics import Magnetics\n",
            "from pyleecan._core.logger_context import get_logger\nfrom pyleecan.magnetics import Magnetics\n",
        ),
    ]:
        assert old in source, old
        source = source.replace(old, new)
    path_mag.write_text(source)
    classes_ready = True  # The package is finished
    mo.md(f"```python\n{source}\n```")
    return (classes_ready,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Loading the files in v2

    Once the package is imported, its classes are known by their name: the files saved with v1 load. Saved again, the
    table is a file of v2 (its interpolant left out).
    """)
    return


@app.cell
def _(classes_ready, load, mo, sys, table_json, work):
    import importlib

    from pyleecan.output import OutElec, OutMag, Output
    from pyleecan.simulation import OPdq

    # Import the package of the classes (in the working folder), then load the table of v1
    assert classes_ready
    if str(work) not in sys.path:
        sys.path.insert(0, str(work))
    my_classes = importlib.import_module("my_classes")
    table = load(table_json)

    # Run the magnetic model of the user on an operating point
    output = Output(elec=OutElec(OP=OPdq(Id_ref=-50, Iq_ref=50)), mag=OutMag())
    my_classes.MagLUT(LUT_enforced=table).run(output=output)

    # Save the table again and read it back
    table.save(work / "results" / "table_v2.json")
    torque_again = load(work / "results" / "table_v2.json").comp_torque(-50, 50)
    mo.md(f"""
    {type(table).__name__}: Id = {table.Id}, Iq = {table.Iq}; torque at Id = -50 A, Iq = 50 A:
    {table.comp_torque(-50, 50)} N.m, by `MagLUT.run`: {output.mag.Tem_av} N.m, from the file saved again:
    {torque_again} N.m.
    """)
    return output, table, torque_again


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 4. The scripts using these classes

    The code conversion (`pyleecan-migrate my_code/`) changes the imports and the containers of the methods, and
    reports the rest. Given the classes (`--classes`, `--methods`, `--package`), it imports them from their new
    package. Without `--write`, it shows the changes only (`--diff`); then `--write` (and `--report todo.json` for the
    list of what is left), and the lines reported by hand: here the `.h5` file becomes `results/table.json`.
    `pyleecan-migrate --guide` explains each kind of report, for people and AI agents.
    """)
    return


@app.cell
def _(Path, migrate, mo, v1_dir, work):
    # Write a script of v1 using the classes, and show what the tool changes
    scripts_dir = work / "scripts"
    scripts_dir.mkdir(exist_ok=True)
    (scripts_dir / "torque.py").write_text(
        "from pyleecan.Functions.load import load\n"
        "from pyleecan.Classes.OPdq import OPdq\n"
        "from pyleecan.Classes.MagLUT import MagLUT\n\n"
        'table = load("results/table.h5")\n'
        "mag = MagLUT(LUT_enforced=table)\n"
        "OP = OPdq(Id_ref=-50, Iq_ref=50)\n"
        "print(table.comp_torque(OP.Id_ref, OP.Iq_ref))\n"
    )
    classes = [
        "--classes",
        str(v1_dir / "ClassesRef"),
        "--methods",
        str(v1_dir / "Methods"),
    ]
    mo.md(
        f"```diff\n{migrate(str(Path(scripts_dir)), '--diff', *classes, '--package', 'my_classes')}\n```"
    )
    return


@app.cell
def test_migrated_classes(output, table, torque_again):
    # The table of v1 with the migrated classes: 40 N.m at Id = -50 A, Iq = 50 A (the middle of the grid)
    assert table.comp_torque(-50, 50) == 40
    assert output.mag.Tem_av == 40
    assert torque_again == 40
    return


if __name__ == "__main__":
    app.run()
