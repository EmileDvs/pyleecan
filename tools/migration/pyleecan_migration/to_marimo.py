"""Convert a Jupyter notebook using pyleecan v1 to a marimo notebook using v2.

The code cells are converted as any notebook (``convert_notebook``), then ``marimo convert`` writes the marimo
notebook, then what marimo runs differently from Jupyter is reported:

- a cell which modifies an object made in another cell (``stator.slot = ...``): marimo runs a cell with the cells
  whose names it reads, so such a cell is skipped when the object is read elsewhere (a test cell, ``marimo run``);
  the object is to be completed in the cell which creates it;
- the IPython magics (``%run``, ``!pip``...) and the cells marimo could not parse.
"""

import ast
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pyleecan_migration.convert import MigrationMap, Report, convert_notebook

MUTATING_METHODS = {
    "append",
    "extend",
    "insert",
    "update",
    "pop",
    "remove",
    "clear",
    "setdefault",
    "sort",
}
"""Methods modifying their object in place"""

MARIMO_TODO = {
    "mutation": (
        "{name} is made in another cell: marimo runs a cell with the cells whose names it reads, so this one is"
        " skipped when {name} is read elsewhere; complete {name} in the cell which creates it"
    ),
    "magic": "IPython magic, not run by marimo: {code}",
    "unparsable": "cell not parsed by marimo (a magic or a syntax of IPython): rewrite it",
}
"""Messages of what marimo runs differently from Jupyter"""


def convert_to_marimo(path, output=None, migration_map=None):
    """Convert a Jupyter notebook (.ipynb) of pyleecan v1 to a marimo notebook (.py) of v2.

    Parameters
    ----------
    path : str or Path
        Jupyter notebook
    output : str or Path, optional
        marimo notebook written (default: the name of the notebook with .py)
    migration_map : MigrationMap, optional
        Migration map (default: the one of the package)

    Returns
    -------
    output : Path
        marimo notebook written
    report : Report
        Changes of the code, and what is left to do (the conversion of the code, then the marimo notebook)
    """
    path = Path(path)
    output = Path(output) if output else path.with_suffix(".py")

    # Convert the code cells from v1 to v2
    text = path.read_bytes().decode("utf-8-sig")
    converted, report = convert_notebook(
        text, migration_map or MigrationMap(), str(path)
    )

    # Write the marimo notebook from the converted one
    with tempfile.TemporaryDirectory() as folder:
        notebook = Path(folder) / path.name
        notebook.write_text(converted, encoding="utf-8")
        subprocess.run(
            [*marimo_command(), "convert", str(notebook), "-o", str(output)],
            check=True,
            capture_output=True,
        )

    # Report what marimo runs differently (the lines of the marimo notebook)
    for item in marimo_pitfalls(output.read_text(encoding="utf-8")):
        report.add(item["line"], item["kind"], item["message"])
    return output, report


def marimo_command():
    """Command running marimo: its module in this Python, or the marimo of the path."""
    if importlib.util.find_spec("marimo") is not None:
        return [sys.executable, "-m", "marimo"]
    if shutil.which("marimo"):
        return ["marimo"]
    raise RuntimeError(
        "marimo is needed: uvx --with marimo --from tools/migration pyleecan-migrate marimo ..."
    )


def marimo_pitfalls(source):
    """What a marimo notebook runs differently from Jupyter: by line, its kind and message.

    Parameters
    ----------
    source : str
        Text of a marimo notebook

    Returns
    -------
    items : list
        {"line", "kind": "marimo", "message"} of each pitfall
    """
    items = []

    # Report the magics left as comments by marimo convert, and the cells it could not parse
    for number, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()
        if (
            stripped.startswith("# %")
            and "supported automatically" not in stripped
            or stripped.startswith("# !")
        ):
            items.append(_item(number, "magic", code=stripped[2:]))
        elif "app._unparsable_cell(" in stripped:
            items.append(_item(number, "unparsable"))

    # Report the cells modifying an object of another cell (their arguments: the names read from other cells)
    for cell in ast.parse(source).body:
        if not isinstance(cell, ast.FunctionDef) or not _is_cell(cell):
            continue
        read = {argument.arg for argument in cell.args.args}
        for node in ast.walk(cell):
            for name in _modified_names(node):
                if name in read:
                    items.append(_item(node.lineno, "mutation", name=name))
    return sorted(items, key=lambda item: item["line"])


def _is_cell(function):
    """The function is a cell of marimo (decorated by app.cell)."""
    for decorator in function.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Attribute) and target.attr == "cell":
            return True
    return False


def _item(line, kind, **fields):
    """Pitfall of a line of the notebook."""
    return {
        "line": line,
        "kind": "marimo",
        "message": MARIMO_TODO[kind].format(**fields),
    }


def _modified_names(node):
    """Names whose object the node modifies in place (an attribute or item set, a method modifying its object)."""
    if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        return [name for target in targets if (name := _root(target)) is not None]
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in MUTATING_METHODS
        and (name := _root(node.func.value, is_object=True)) is not None
    ):
        return [name]
    return []


def _root(target, is_object=False):
    """Name of the object an attribute or item belongs to (None for a plain name assigned)."""
    if isinstance(target, ast.Name):
        return target.id if is_object else None
    while isinstance(target, (ast.Attribute, ast.Subscript)):
        target = target.value
    return target.id if isinstance(target, ast.Name) else None


__all__ = ["Report", "convert_to_marimo", "marimo_pitfalls"]
