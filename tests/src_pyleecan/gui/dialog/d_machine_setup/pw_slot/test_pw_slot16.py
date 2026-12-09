import sys

from numpy import pi
from PySide6 import QtWidgets

from pyleecan.gui.dialog.d_machine_setup.sw_slot.pw_slot16.pw_slot16 import PWSlot16
from pyleecan.gui.dialog.d_mat_lib.d_mat_lib import LIB_KEY, MACH_KEY
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.material.material import Material
from pyleecan.slot.slot_w16 import SlotW16
from tests.src_pyleecan.gui import incomplete  # Set unit as [m]


class TestPWSlot16:
    """Test that the widget PWSlot16 behave like it should."""

    @classmethod
    def setup_class(cls):
        """Start the app for the test."""
        print("\nStart Test TestPWSlot16")
        if not QtWidgets.QApplication.instance():
            cls.app = QtWidgets.QApplication(sys.argv)
        else:
            cls.app = QtWidgets.QApplication.instance()

    @classmethod
    def teardown_class(cls):
        """Exit the app after the test."""
        cls.app.quit()

    def setup_method(self):
        """Run at the beginning of every test to setup the gui."""
        self.material_dict = {LIB_KEY: list(), MACH_KEY: list()}
        self.mat1 = Material(name="Mat1")
        self.mat2 = Material(name="Mat2")
        self.mat3 = Material(name="M400-50A")
        self.mat4 = Material(name="Mat4")
        self.material_dict[LIB_KEY] = [
            self.mat1,
            self.mat2,
            self.mat3,
        ]
        self.material_dict[MACH_KEY] = [
            self.mat4,
        ]
        self.test_obj = LamSlotWind(Rint=0.1, Rext=0.5, mat_type=self.mat3)
        self.test_obj.slot = SlotW16(H0=0.10, H2=0.12, W0=0.13, W3=0.14, R1=0.15)
        self.widget = PWSlot16(self.test_obj, self.material_dict)

    def test_init(self):
        """Check that the Widget spinbox initialise to the lamination value."""

        assert self.widget.lf_H0.value() == 0.10
        assert self.widget.lf_H2.value() == 0.12
        assert self.widget.lf_W0.value() == 0.13
        assert self.widget.lf_W3.value() == 0.14
        assert self.widget.lf_R1.value() == 0.15
        assert not self.widget.g_wedge.isChecked()

    def test_output_txt(self):
        """Check that the Output text is computed and correct."""
        self.test_obj = LamSlotWind(
            Rint=92.5e-3,
            Rext=0.5,
            is_internal=True,
            is_stator=True,
            L1=0.95,
            Nrvd=1,
            Wrvd=0.05,
        )
        self.test_obj.slot = SlotW16(
            Zs=6, W0=2 * pi / 60, W3=30e-3, H0=10e-3, H2=70e-3, R1=15e-3
        )
        self.widget = PWSlot16(self.test_obj)
        assert self.widget.w_out.out_slot_height.text() == "Slot height: 0.08 [m]"

    def test_check(self):
        """Check that the check is working correctly."""

        self.test_obj = LamSlotWind(Rint=92.5e-3, Rext=0.5, is_internal=False)
        self.test_obj.slot = incomplete(
            SlotW16, H0=None, H2=0.12, W0=0.13, W3=0.14, R1=0.16
        )
        self.widget = PWSlot16(self.test_obj)
        assert self.widget.check(self.test_obj) == "You must set H0 !"
        self.test_obj.slot = incomplete(
            SlotW16, H0=0.10, H2=None, W0=0.13, W3=0.14, R1=0.16
        )
        assert self.widget.check(self.test_obj) == "You must set H2 !"
        self.test_obj.slot = incomplete(
            SlotW16, H0=0.10, H2=0.12, W0=None, W3=0.14, R1=0.16
        )
        assert self.widget.check(self.test_obj) == "You must set W0 !"
        self.test_obj.slot = incomplete(
            SlotW16, H0=0.10, H2=0.12, W0=0.13, W3=None, R1=0.16
        )
        assert self.widget.check(self.test_obj) == "You must set W3 !"
        self.test_obj.slot = incomplete(
            SlotW16, H0=0.10, H2=0.12, W0=0.13, W3=0.14, R1=None
        )
        assert self.widget.check(self.test_obj) == "You must set R1 !"

    def test_set_wedge(self):
        """Check that the GUI enables to edit the wedges."""
        self.widget.apply_draft()
        assert self.test_obj.slot.wedge_mat is None
        assert not self.widget.g_wedge.isChecked()
        # Add new wedge
        assert self.widget.w_wedge_mat.c_mat_type.count() == 0
        self.widget.g_wedge.setChecked(True)
        assert self.widget.w_wedge_mat.c_mat_type.count() == 4
        self.widget.apply_draft()
        assert self.test_obj.slot.wedge_mat is not None
        assert self.test_obj.slot.wedge_mat.name == "M400-50A"
        # Change material
        assert self.widget.w_wedge_mat.c_mat_type.currentIndex() == 2
        self.widget.w_wedge_mat.c_mat_type.setCurrentIndex(0)
        self.widget.apply_draft()
        assert self.test_obj.slot.wedge_mat is not None
        assert self.test_obj.slot.wedge_mat.name == "Mat1"
        # Remove wedge
        self.widget.g_wedge.setChecked(False)
        self.widget.apply_draft()
        assert self.test_obj.slot.wedge_mat is None
        # Add wedge again
        self.widget.g_wedge.setChecked(True)
        assert self.widget.w_wedge_mat.c_mat_type.count() == 4
        self.widget.apply_draft()
        assert self.test_obj.slot.wedge_mat is not None
        assert self.test_obj.slot.wedge_mat.name == "M400-50A"
