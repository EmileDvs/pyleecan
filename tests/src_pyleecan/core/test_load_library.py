"""Machines and materials of the library of pyleecan."""

import re
from pathlib import Path

import pytest

import pyleecan
from pyleecan import library_path, load_machine, load_material
from pyleecan._core.equality import differences
from pyleecan._core.errors import LoadWrongTypeError
from pyleecan._core.io.load import library_files
from pyleecan.definitions import DATA_DIR
from pyleecan.machine import Machine, MachineIPMSM, MachineSCIM, WindingSC
from pyleecan.material import Material


@pytest.mark.parametrize("path", sorted(Path(DATA_DIR, "machine").rglob("*.json")))
def test_machines(path):
    machine = load_machine(path.stem)
    assert isinstance(machine, Machine) and machine == pyleecan.load(path.as_posix())


@pytest.mark.parametrize("path", sorted(Path(DATA_DIR, "material").rglob("*.json")))
def test_materials(path):
    assert isinstance(load_material(path.stem), Material)


def test_unknown():
    with pytest.raises(ValueError, match="No machine 'toyota' .* Toyota_Prius"):
        load_machine("toyota")
    with pytest.raises(ValueError, match="No material '../machine/Benchmark'"):
        load_material("../machine/Benchmark")
    with pytest.raises(AttributeError, match="load_nothing"):
        pyleecan.load_nothing  # noqa: B018 (the access raises)


def test_no_path_of_an_author():
    """The files of the library do not hold folders of a computer."""
    for path in Path(DATA_DIR).rglob("*.json"):
        text = path.read_text(encoding="utf-8")
        assert re.search(r'"(?:[A-Za-z]:[/\\]|/home/|/Users/)', text) is None, path.name


@pytest.mark.parametrize("folder", ["machine", "material"])
def test_subfolders(folder):
    """Files in subfolders only (by type), each name once in the library."""
    paths = sorted(Path(DATA_DIR, folder).rglob("*.json"))
    assert not list(Path(DATA_DIR, folder).glob("*.json"))
    assert len({path.stem for path in paths}) == len(paths)
    assert sorted(library_files(folder)) == sorted(path.stem for path in paths)


def test_machine_folder_of_its_type():
    """library/machine/<class without "Machine", in lowercase>/<name>.json."""
    for name, path in library_files("machine").items():
        machine = load_machine(name)
        assert (
            Path(path).parent.name
            == type(machine).__name__.removeprefix("Machine").lower()
        )


def test_squirrel_cages():
    """A squirrel cage has one bar per slot (Ntcoil 1, used by the skin effect of the Joule losses)."""
    for name in library_files("machine"):
        machine = load_machine(name)
        for lam in machine.get_lam_list():
            if isinstance(getattr(lam, "winding", None), WindingSC):
                assert lam.winding.Ntcoil == 1, name


def test_library_path():
    path = library_path("machine", "Toyota_Prius")
    assert path == library_path("machine", "Toyota_Prius.json")
    assert path.endswith("machine/ipmsm/Toyota_Prius.json")
    assert library_path("material", "M400-50A").endswith(
        "material/lamination/M400-50A.json"
    )
    with pytest.raises(ValueError, match="No machine 'Prius'"):
        library_path("machine", "Prius")


def test_load_machine_kind():
    """The class given is checked (its daughters too); another one is refused."""
    machine = load_machine("Toyota_Prius", MachineIPMSM)
    assert type(machine) is MachineIPMSM
    assert isinstance(load_machine("Toyota_Prius", Machine), MachineIPMSM)
    with pytest.raises(
        LoadWrongTypeError, match="MachineIPMSM is loaded, a MachineSCIM"
    ):
        load_machine("Toyota_Prius", MachineSCIM)
    with pytest.raises(LoadWrongTypeError, match="a Machine expected"):
        pyleecan.load(library_path("material", "Copper1"), Machine)


@pytest.mark.parametrize("path", library_files("machine"), ids=lambda p: Path(p).stem)
def test_machine_magnet_grades(path):
    """A magnet of a library machine named after a grade of the library has its values (the GUI renames it "_old").

    The grades with a demagnetization curve (N42SH, N42UH); the other materials of most machines differ from the
    library ones (backlog).
    """
    grades = {name: load_material(name) for name in ("N42SH", "N42UH")}
    different = [
        material.name
        for material in load_machine(path).get_material_dict().values()
        if material.name in grades
        and differences(
            material, grades[material.name], ignore=["self.name", "self.path"]
        )
    ]
    assert not different, f"grades differing from the library ones: {different}"
