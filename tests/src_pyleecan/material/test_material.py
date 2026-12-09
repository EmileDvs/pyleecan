"""Material: the magnetic properties a complete material always has."""

import json

import pytest

from pyleecan import load
from pyleecan._core.errors import CheckTypeError
from pyleecan.material.mat_magnetics import MatMagnetics
from pyleecan.material.material import Material


def test_required():
    """None refused for the magnetic properties of a material."""
    with pytest.raises(CheckTypeError):
        Material(mag=None)


def test_none_in_file_is_default(tmp_path):
    """mag: null (v1 files of the conductors and insulators) loads the default."""
    path = tmp_path / "material.json"
    Material(name="Copper").save(str(path))
    data = json.loads(path.read_text(encoding="utf-8"))
    data["mag"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    assert load(str(path)).mag == MatMagnetics()
