"""get_nb_cores: the logical and physical cores of the computer."""

import os

from pyleecan._core import cpus
from pyleecan._core.cpus import get_nb_cores


def test_nb_cores():
    """The logical cores of os.cpu_count, the physical ones between 1 and them."""
    assert get_nb_cores(logical=True) == (os.cpu_count() or 1)
    assert 1 <= get_nb_cores(logical=False) <= get_nb_cores(logical=True)
    assert cpus._nb_physical_cores() is not None  # Read on Windows, Linux and macOS


def test_physical_not_read(monkeypatch):
    """The physical cores not read: the logical ones."""
    monkeypatch.setattr(cpus, "_nb_physical_cores", lambda: None)
    assert get_nb_cores(logical=False) == get_nb_cores(logical=True)
