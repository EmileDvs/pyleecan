"""WGuiOption: another folder of materials, loaded in the machine setup and the material library."""

from pyleecan import load_machine
from pyleecan._core.io.load import LIB_KEY, MACH_KEY, load_matlib
from pyleecan.definitions import config_dict
from pyleecan.gui.dialog.d_machine_setup.d_machine_setup import DMachineSetup
from pyleecan.gui.dialog.d_mat_lib.d_mat_lib import DMatLib
from pyleecan.gui.widgets.gui_option.w_gui_option import WGuiOption
from pyleecan.material.material import Material


def test_change_matlib_dir(qapp, tmp_path, monkeypatch):
    """The materials of the new folder are added to the library (load_mat_ref did not exist)."""
    monkeypatch.setitem(
        config_dict["MAIN"], "MATLIB_DIR", config_dict["MAIN"]["MATLIB_DIR"]
    )

    # Save a material in a new folder
    folder = tmp_path / "matlib"
    folder.mkdir()
    Material(name="My_steel").save((folder / "My_steel.json").as_posix())

    # Open the machine setup and the library as the GUI does (one material dict)
    material_dict = load_matlib(is_library=True)
    machine = load_machine("Toyota_Prius")
    machine.rotor.mat_type.name = "My_lamination"  # A material of the machine only
    setup = DMachineSetup(machine=machine, material_dict=material_dict)
    matlib = DMatLib(material_dict=material_dict)
    option = WGuiOption(machine_setup=setup, matlib=matlib)

    # Select the new folder
    option.w_matlib_path.set_path_txt(folder.as_posix())
    option.w_matlib_path.set_obj_path()

    # Check the configuration, the setup and the library dialog
    assert config_dict["MAIN"]["MATLIB_DIR"] == folder.as_posix()
    names = [material.name for material in setup.material_dict[LIB_KEY]]
    assert "My_steel" in names and "M400-50A" in names
    assert setup.material_dict[MACH_KEY]  # The materials of the machine kept
    assert [material.name for material in matlib.material_dict[LIB_KEY]] == names
    assert matlib.nav_mat.count() == len(names)
