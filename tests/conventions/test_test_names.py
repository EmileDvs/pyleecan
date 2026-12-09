"""Test modules of tests/src_pyleecan named after the module they test: test_<module>[_<feature>].py."""

from pathlib import Path

from pyleecan.definitions import MAIN_DIR
from tests.data import TEST_DIR

TESTS = Path(TEST_DIR) / "src_pyleecan"
"""Mirror of src/pyleecan"""


def test_names():
    """Each test module (GUI apart) starts with the name of a module of the package."""
    modules = {path.stem for path in Path(MAIN_DIR).rglob("*.py")}
    wrong = set()
    for path in TESTS.rglob("test_*.py"):
        name = path.relative_to(TESTS).as_posix()
        if name.startswith("gui/"):
            continue
        stem = path.stem.removeprefix("test_")
        if not any(
            stem == module or stem.startswith(module + "_") for module in modules
        ):
            wrong.add(name)
    assert wrong == set(), "test_<module>[_<feature>].py"
