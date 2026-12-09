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


def pytest_collect_file(parent, file_path):
    """Collect the notebooks of the documentation as test modules."""
    is_notebook = (
        file_path.suffix == ".py"
        and file_path.parent.parent == DOCS
        and file_path.parent.name in NOTEBOOK_DIRS
    )
    # A notebook given on the command line is collected by pytest itself (without the markers of its tools)
    if is_notebook and not parent.session.isinitpath(file_path):
        return Notebook.from_parent(parent, path=file_path)
    return None


class Notebook(pytest.Module):
    """A marimo notebook: its test cells, marked femm when it uses FEMM."""

    def collect(self):
        """Test cells of the notebook, with the markers of its tools."""
        items = list(super().collect())
        if "MagFEMM" in self.path.read_text(encoding="utf-8"):
            for item in items:
                item.add_marker(pytest.mark.femm)
        return items
