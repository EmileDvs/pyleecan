"""Tests of the marimo notebooks of the documentation: the cells named ``test_*``, collected by pytest.

A notebook runs its ``test_*`` cells with the cells they depend on (marimo); a notebook using FEMM is marked
``femm`` (skipped without FEMM, see the conftest.py of the root).
"""

from pathlib import Path

import pytest

NOTEBOOK_DIRS = ("getting_started", "use_cases", "how_to", "explanation")
"""Folders of the documentation holding marimo notebooks"""

DOCS = Path(__file__).resolve().parent
"""Folder of the documentation"""


def is_notebook(path):
    """The file is a marimo notebook of the documentation."""
    return (
        path.suffix == ".py"
        and path.parent.parent == DOCS
        and path.parent.name in NOTEBOOK_DIRS
    )


def pytest_collect_file(parent, file_path):
    """Collect the notebooks of the documentation as test modules."""
    # A notebook given on the command line is collected by pytest itself
    if is_notebook(file_path) and not parent.session.isinitpath(file_path):
        return pytest.Module.from_parent(parent, path=file_path)
    return None


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    """Mark femm the test cells of the notebooks using FEMM (before the tests of a missing tool are skipped)."""
    uses_femm = {}
    for item in items:
        path = Path(item.path)
        if is_notebook(path):
            if path not in uses_femm:
                uses_femm[path] = "MagFEMM" in path.read_text(encoding="utf-8")
            if uses_femm[path]:
                item.add_marker(pytest.mark.femm)
