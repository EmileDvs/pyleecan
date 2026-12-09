import sys

from PySide6 import QtWidgets

from pyleecan.gui.dialog.d_machine_setup.sm_hole_mag.p_hole_m61.p_hole_m61 import (
    PHoleM61,
)
from pyleecan.gui.dialog.d_mat_lib.d_mat_lib import LIB_KEY, MACH_KEY
from pyleecan.machine.lam_hole import LamHole
from pyleecan.material.material import Material
from pyleecan.slot.hole_m61 import HoleM61


class TestPHoleM61:
    """Test that the widget PHoleM61 behave like it should."""

    @classmethod
    def setup_class(cls):
        """Start the app for the test."""
        print("\nStart Test TestPHoleM61")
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
        test_obj = LamHole(Rint=0.1, Rext=0.5)
        test_obj.hole = list()
        test_obj.hole.append(
            HoleM61(
                H0=0.11,
                H1=0.12,
                H2=0.18,
                W0=0.13,
                W1=0.14,
                W2=0.15,
                W3=0.17,
            )
        )

        material_dict = {LIB_KEY: list(), MACH_KEY: list()}
        material_dict[LIB_KEY] = [
            Material(name="Magnet0"),
            Material(name="Magnet1"),
            Material(name="Magnet2"),
            Material(name="Magnet3"),
        ]

        self.widget = PHoleM61(test_obj.hole[0], material_dict, lam=test_obj)
        self.test_obj = test_obj
        self.material_dict = material_dict

    def test_init(self):
        """Check that the Widget spinbox initialise to the lamination value."""

        assert self.widget.lf_H0.value() == 0.11
        assert self.widget.lf_H1.value() == 0.12
        assert self.widget.lf_H2.value() == 0.18
        assert self.widget.lf_W0.value() == 0.13
        assert self.widget.lf_W1.value() == 0.14
        assert self.widget.lf_W2.value() == 0.15
        assert self.widget.lf_W3.value() == 0.17

        assert not self.widget.w_mat_1.isHidden()

        self.test_obj.hole[0] = HoleM61(
            H0=0.21, H1=0.22, H2=0.18, W0=0.23, W1=0.24, W2=0.25, W3=0.27
        )
        self.widget = PHoleM61(
            self.test_obj.hole[0], self.material_dict, lam=self.test_obj
        )
        assert self.widget.lf_H0.value() == 0.21
        assert self.widget.lf_H1.value() == 0.22
        assert self.widget.lf_W0.value() == 0.23
        assert self.widget.lf_W1.value() == 0.24
        assert self.widget.lf_W2.value() == 0.25
        assert self.widget.lf_W3.value() == 0.27
