from PySide6.QtWidgets import QDialog

from pyleecan._core.config.config import save_config_dict
from pyleecan._core.io.load import load_matlib
from pyleecan.definitions import config_dict
from pyleecan.gui import gui_option
from pyleecan.gui.widgets.gui_option.ui_gui_option import Ui_GUIOption


class WGuiOption(Ui_GUIOption, QDialog):
    """Dialog of the options of the GUI."""

    def __init__(self, machine_setup=None, matlib=None):
        """
        WGuiOption enable to modify some option in the GUI such as: - units - material library folder.

        Parameters
        ----------
        machine_setup: DMachineSetup
            Machine widget
        matlib : DMatLib
            Material Library Dialog
        """
        QDialog.__init__(self)
        self.setupUi(self)
        # Matlib path selector setup
        self.w_matlib_path.verbose_name = "Matlib directory"
        self.w_matlib_path.is_file = False
        self.w_matlib_path.set_path_txt(config_dict["MAIN"]["MATLIB_DIR"])
        self.w_matlib_path.update_widget()

        self.machine_setup = machine_setup  # DMachineSetup to access to the machine
        self.matlib = matlib  # dmatlib to access to the material library

        self.c_unit_m.setCurrentIndex(gui_option.unit.unit_m)
        self.c_unit_m2.setCurrentIndex(gui_option.unit.unit_m2)

        # Connections
        self.w_matlib_path.pathChanged.connect(self.change_matlib_dir)
        self.c_unit_m.currentTextChanged.connect(self.set_unit_m)
        self.c_unit_m2.currentTextChanged.connect(self.set_unit_m2)

    def change_matlib_dir(self):
        """
        Change the matlib directory and load the new matlib.
        """
        matlib_path = self.w_matlib_path.get_path()
        config_dict["MAIN"]["MATLIB_DIR"] = matlib_path
        save_config_dict(config_dict)

        # Load the library of the folder, of pyleecan and of the machine (as at the start of the GUI)
        machine = None if self.machine_setup is None else self.machine_setup.machine
        material_dict = load_matlib(
            matlib_path=matlib_path, machine=machine, is_library=True
        )

        # Update the materials of the machine setup (in place: shared with its pages)
        if self.machine_setup is not None:
            self.machine_setup.material_dict.clear()
            self.machine_setup.material_dict.update(material_dict)
            material_dict = self.machine_setup.material_dict

        # Show the new library in the material dialog
        if self.matlib is not None:
            self.matlib.set_material_dict(material_dict)

    def set_unit_m(self):
        """Update the value of unit_m."""
        global gui_option
        gui_option.unit.unit_m = self.c_unit_m.currentIndex()
        config_dict["GUI"]["UNIT_M"] = gui_option.unit.unit_m
        save_config_dict(config_dict)

    def set_unit_m2(self):
        """Update the value of unit_m2."""
        global gui_option
        gui_option.unit.unit_m2 = self.c_unit_m2.currentIndex()
        config_dict["GUI"]["UNIT_M2"] = gui_option.unit.unit_m2
        save_config_dict(config_dict)
